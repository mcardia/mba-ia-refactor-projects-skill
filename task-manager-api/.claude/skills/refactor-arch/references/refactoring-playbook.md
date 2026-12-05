# Refactoring playbook (Phase 3)

14 transformations. Each one states the anti-patterns it removes, the steps, and a before/after
example. Examples use neutral names and Python or JavaScript; apply the **same idea** idiomatically
in the project's stack and keep the project's own names, keys and messages.

General rules for every transformation:

- Change one concern at a time; keep the app runnable between steps.
- Keep route paths, methods, status codes and success payloads (contract in `mvc-guidelines.md`).
- Search the whole project for every use of a symbol before moving, renaming or deleting it.

## Execution order

1. T-01 config -> 2. T-13 deprecated APIs and T-14 constants/logging (small, mechanical)
3. T-02 queries, T-03 credentials, T-08 transactions, T-10 N+1 (in the data-access code, wherever it lives now)
4. T-05 split into layers, T-07 state and injection, T-11 duplication
5. T-06 logic out of controllers, T-09 async flow
6. T-12 validation and error handling, T-04 admin guard
7. Entry point wiring, dead-code cleanup (T-14), README/manifest updates, validation.

## Finding -> transformation

| Anti-pattern | Transformation |
|---|---|
| AP-01 hardcoded secrets | T-01 |
| AP-02 SQL injection | T-02 |
| AP-03 insecure credentials | T-03 |
| AP-04 unprotected endpoints | T-04 |
| AP-05 God class/module | T-05 (+ T-06, T-07) |
| AP-06 logic in controllers | T-06 |
| AP-07 data access outside models | T-05, T-06 |
| AP-08 global state, AP-09 coupling | T-07 |
| AP-10 non-atomic writes/integrity | T-08 |
| AP-11 callback hell | T-09 |
| AP-12 insecure runtime config | T-01, T-12 |
| AP-13 N+1 | T-10 |
| AP-14 duplication | T-11 |
| AP-15 validation, AP-16 errors, AP-18 contract | T-12 |
| AP-17 deprecated APIs | T-13 |
| AP-19 magic values, AP-20 naming, AP-21 logging, AP-22 dead code | T-14 |

---

## T-01 Extract configuration to a config module
**Fixes**: AP-01, AP-12 (and AP-19 for settings).
**Steps**: list every secret, port, URI, flag and host literal; create one config module reading
environment variables; give development-safe defaults that are **not** real secrets; update every
consumer; add `.env.example` (placeholders) and document variables in the project README.

Before (Python):
```python
app.config["SECRET_KEY"] = "change-me"
app.run(host="0.0.0.0", debug=True)
```
After:
```python
# config/settings.py
import os
import secrets

class Settings:
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)  # random per boot if unset
    DEBUG = os.environ.get("APP_DEBUG", "0") == "1"
    HOST = os.environ.get("APP_HOST", "127.0.0.1")
    PORT = int(os.environ.get("APP_PORT", "5000"))
    DATABASE_PATH = os.environ.get("DATABASE_PATH", "app.db")
    ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")      # empty => admin endpoints disabled
```
Before (Node):
```js
const config = { storePassword: "s3cret", mailerApiKey: "key-abc123", port: 3000 };
```
After:
```js
// src/config/index.js
module.exports = {
  port: Number(process.env.PORT) || 3000,
  mailerApiKey: process.env.MAILER_API_KEY || '',
  adminToken: process.env.ADMIN_TOKEN || '',
};
```
Unused credentials (never read anywhere) are deleted, not moved.

## T-02 Parameterize every query
**Fixes**: AP-02.
**Steps**: find every query built from variables; replace values with bound parameters; for `LIKE`
bind the pattern (`%term%`) as the parameter; identifiers (table/column/order-by) cannot be bound:
choose them from a fixed whitelist; build optional filters by appending clauses and parameters in
parallel.

Before:
```python
cur.execute("SELECT * FROM members WHERE member_code = '" + member_code + "'")
cur.execute("SELECT * FROM books WHERE title LIKE '%" + term + "%'")
```
After:
```python
cur.execute("SELECT * FROM members WHERE member_code = ?", (member_code,))
cur.execute("SELECT * FROM books WHERE title LIKE ?", (f"%{term}%",))

clauses, params = ["1=1"], []
if genre:
    clauses.append("genre = ?"); params.append(genre)
if year_from is not None:
    clauses.append("year >= ?"); params.append(year_from)
rows = conn.execute("SELECT * FROM books WHERE " + " AND ".join(clauses), params).fetchall()
```
Node: `db.get("SELECT * FROM members WHERE member_code = ?", [memberCode], cb)`. ORMs: use the query API; never
interpolate into `text()`/`raw()`.

## T-03 Secure credential handling
**Fixes**: AP-03.
**Steps**: hash passwords with a salted, slow hash from the stack's standard tooling; verify with the
library's constant-time check; remove password/hash fields from every serializer and response;
remove secrets and personal data from logs and from status/diagnostic payloads; hash seed passwords; replace
guessable tokens with signed ones; remove default-password fallbacks. Keep the existing column and
keep seed credentials usable. If a database with legacy plaintext/weak values may already exist,
verify the legacy format once and re-hash on successful login.

Before (Python):
```python
member.secret = hashlib.sha1(raw.encode()).hexdigest()
return {"id": m.id, "member_code": m.member_code, "secret": m.secret}
token = "session-" + str(m.id)
```
After:
```python
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer

member.secret = generate_password_hash(raw)
ok = check_password_hash(member.secret, candidate)
def serialize_member(m):                     # no secret field, ever
    return {"id": m.id, "member_code": m.member_code, "role": m.role}
token = URLSafeTimedSerializer(Settings.SECRET_KEY).dumps({"uid": m.id})
```
Before (Node):
```js
function homeMadeHash(raw) { /* reversible encoding, truncated */ }
console.log(`Mailing ${member.address} with key ${config.mailerApiKey}`);
```
After:
```js
const crypto = require('crypto');
const hashPassword = (pwd) => {
  const salt = crypto.randomBytes(16);
  return `${salt.toString('hex')}:${crypto.scryptSync(pwd, salt, 64).toString('hex')}`;
};
const verifyPassword = (pwd, stored) => {
  const [salt, hash] = String(stored).split(':');
  if (!salt || !hash) return false;
  const candidate = crypto.scryptSync(pwd, Buffer.from(salt, 'hex'), 64);
  return crypto.timingSafeEqual(candidate, Buffer.from(hash, 'hex'));
};
logger.info('Sending reminder', { memberId: member.id });            // never the address or the key
```

## T-04 Protect privileged and destructive endpoints
**Fixes**: AP-04.
**Scope**: guard by effect, not by URL. Start from the `Impact` of each AP-04 finding and guard
every route through which it can be produced: the routes the finding names, and every other route
with the same effect (a per-record read of data whose listing you guard; an update that can
overwrite, empty or detach what a guarded delete protects; another field of the same record). A
route stays open only when none of those impacts can be produced through it, typically creating a
record with default privileges or reading data that is neither account data nor the whole data set
of other users. A write to a **user account** is never an ordinary write: whoever can change
another account's password or e-mail can log in as that account. After guarding, repeat each
impact as an anonymous caller and as an account you registered yourself; what still works is
either guarded now or reported as remaining. Pick the guard by what the project has:
if it already has a login that issues a token, use the **session variant** at the end of this
section (validate the token, require the user's role); if it has no login, use the admin-token
header guard below.
**Steps**: list admin/destructive/privileged routes; put a guard in front of each (middleware or
decorator) that checks an admin token from configuration; if the token is not configured the
endpoint is disabled (403). Never let a client set its own `role`. An endpoint that runs
client-supplied SQL is removed unless the contract must be preserved: then keep it behind the guard
**and** an explicit opt-in flag, limited to one read-only statement. If the project has no
authentication system at all, add only this minimal guard and say in the summary that the project
has no authentication system (AP-04 stays under Remaining while any of its impacts is reachable);
do not invent a full auth framework.

Before:
```python
@app.route("/maintenance/sql", methods=["POST"])
def run_statement():
    cursor.execute(request.get_json()["statement"])
```
After:
```python
import hmac
from functools import wraps

def require_admin(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        expected = Settings.ADMIN_TOKEN
        if not expected:
            raise ForbiddenError("Endpoint disabled")
        supplied = request.headers.get("X-Admin-Token", "")
        if not hmac.compare_digest(supplied, expected):
            raise UnauthorizedError("Admin token required")
        return view(*args, **kwargs)
    return wrapper

@views.route("/maintenance/sql", methods=["POST"])
@require_admin
def run_statement():
    return maintenance_controller.run_readonly_statement()
```
Node:
```js
const crypto = require('crypto');
module.exports = (config) => (req, res, next) => {
  if (!config.adminToken) return next(new HttpError(403, 'Endpoint disabled'));
  const supplied = Buffer.from(req.get('X-Admin-Token') || '');
  const expected = Buffer.from(config.adminToken);
  if (supplied.length !== expected.length || !crypto.timingSafeEqual(supplied, expected))
    return next(new HttpError(401, 'Admin token required'));
  next();
};
```

### T-04, session variant: the project already has a login
Use this when the project exposes a login that issues a token (after T-03 the token is signed and
expires). The guard must check **both** the session and the role; a fixed shared header is not
enough here because it never looks at who is calling.

Steps: (1) issue the token at login with the same signer the guard verifies, with an expiry
(configurable); (2) the guard reads `Authorization: Bearer <token>`, verifies signature and expiry,
reloads the user from the database, rejects missing, invalid, expired or disabled users with 401,
and rejects a valid user without the required role with 403; (3) the role and the disabled state come
from the database, never from the token payload or the request; the token is bound to the account
and not only to its id: it carries a value derived from the stored credential (for example a short
digest of the password hash), the guard recomputes it, and a mismatch is a 401, so a token stops
working when the password changes and can never be inherited by a new account that reuses the id;
(4) apply the guard in three levels: the privileged role for routes that destroy data, run raw
statements, expose every account, or create or promote a user to a privileged role; a valid
session for routes that change or remove existing records or read account data; creating a user
with the default role stays anonymous; (5) **every write to an existing user account needs a
session**: updating a user is allowed only to that same user or to the privileged role, and it is
checked before any field is read, so no field (password, e-mail, name) can be changed anonymously
or by another ordinary user. Guarding only the `role` field is not enough: an anonymous caller
would change the admin's password, log in as the admin and escalate anyway. Fields that grant or
remove access (the role, any flag that disables an account) still require the privileged role, also when users edit
their own account, and deleting a user stays a privileged-role route; (6) keep the seed's admin user able to log
in so the guarded routes can be exercised; (7) list the routes that stayed open and, for each, say
why no AP-04 impact can be produced through it.

The account itself is the only per-record ownership check the guard makes. Other resources get the
session level, not an owner check; if that leaves part of an impact reachable (any logged-in account
can change a record created by another), AP-04 is reported as remaining with that sentence.

```python
# middlewares/auth.py
from functools import wraps
from flask import current_app, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

def _signer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"])

def _credential_version(user):               # changes with the password and differs per account
    return hashlib.sha256(user.password.encode()).hexdigest()[:16]

def issue_token(user):                       # called by the login controller
    return _signer().dumps({"uid": user.id, "v": _credential_version(user)})

def current_user():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        raise UnauthorizedError("Authentication token required")
    try:
        claims = _signer().loads(header[len("Bearer "):],
                                 max_age=current_app.config["TOKEN_MAX_AGE_SECONDS"])
    except (BadSignature, SignatureExpired):
        raise UnauthorizedError("Invalid or expired token")
    user = User.get_by_id(claims["uid"])     # role and disabled state come from the database
    if user is None or user.is_disabled():   # map to whatever the project uses to disable accounts
        raise UnauthorizedError("Invalid or expired token")
    if not hmac.compare_digest(str(claims.get("v", "")), _credential_version(user)):
        raise UnauthorizedError("Invalid or expired token")   # password changed or id reused
    return user

def require_session(view):                   # any valid, enabled account
    @wraps(view)
    def wrapper(*args, **kwargs):
        current_user()
        return view(*args, **kwargs)
    return wrapper

def require_role(role):
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if current_user().role != role:
                raise ForbiddenError("Role required: " + role)
            return view(*args, **kwargs)
        return wrapper
    return decorator

def require_self_or_role(role, param="user_id"):
    """Writes to a user account: the account's own session, or the privileged role."""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            user = current_user()                       # 401 without a valid session
            if user.id != kwargs[param] and user.role != role:
                raise ForbiddenError("Not allowed to change another user")
            return view(*args, **kwargs)
        return wrapper
    return decorator

# routes: @require_role("admin") on destructive, raw-statement, role and all-accounts routes;
#         @require_session on routes that change or remove existing records or read account data;
#         @require_self_or_role("admin") on every route that updates an account.
# controller, inside the update: a field that grants or removes access still needs the privileged role
#     if PRIVILEGED_FIELDS & data.keys() and current_user().role != "admin": raise ForbiddenError(...)
```
Node, same idea (the token service is injected; it checks signature and expiry):
```js
module.exports = ({ tokenService, userModel }) => (role) => async (req, res, next) => {
  const [scheme, token] = (req.get('Authorization') || '').split(' ');
  if (scheme !== 'Bearer' || !token) return next(new HttpError(401, 'Authentication token required'));
  const claims = tokenService.verify(token);
  const user = claims && await userModel.findById(claims.uid);
  if (!user || user.disabled || claims.v !== tokenService.credentialVersion(user))
    return next(new HttpError(401, 'Invalid or expired token'));
  if (user.role !== role) return next(new HttpError(403, 'Role required: ' + role));
  req.user = user;
  next();
};
// writes to a user account: same factory, but the account's own session is also accepted
//   if (user.id !== Number(req.params.id) && user.role !== role) -> 403
```

## T-05 Split a God class / God module into layers
**Fixes**: AP-05, AP-07.
**Steps**: (1) list each function/method and tag its responsibility: schema/seed, routing, request
handling, business rule, data access, side effect, formatting; (2) create the layer files from the
layout in `mvc-guidelines.md`; (3) move code by tag, one resource or entity per file; (4) leave the
entry point only wiring; (5) delete the old file once nothing imports it.

Before: one class does everything.
```js
class Library {
  constructor() { this.db = openDatabase(); }
  initSchema() { /* tables + seed */ }
  registerRoutes(app) { /* lending rules, statistics, clean-up, all with SQL */ }
}
```
After:
```
src/
├── app.js                       # wiring only
├── config/index.js
├── database/connection.js       # schema + seed + helpers      (was initSchema)
├── models/{member,book,loan}.js                         (SQL moved here)
├── services/{lendingService,mailer,statisticsService}.js       (use cases)
├── controllers/{loanController,memberController}.js
├── routes/{loanRoutes,memberRoutes}.js
└── middlewares/{errorHandler,authGuard}.js
```
Composition root:
```js
async function main() {
  const db = await createDatabase(config);
  const models = buildModels(db);
  const services = buildServices({ models, config, db });
  const app = express();
  app.use(express.json());
  app.use(buildRoutes(buildControllers({ services, models })));
  app.use(errorHandler);
  app.listen(config.port);
}
```
Flask equivalent: `app.py` keeps `create_app()` and `app.run`; `models/`, `controllers/`,
`views/routes.py`, `middlewares/error_handler.py`, `config/settings.py`, `database/connection.py`.

## T-06 Move business logic out of controllers/routes
**Fixes**: AP-06, AP-07.
**Steps**: leave in the controller only: read input, validate, call, map result to HTTP. Move rules
that concern one entity into the model; flows across entities or with side effects into a service.
Side effects (calls to external systems) go to a service that is injected and logged properly.
Moving a defect is not fixing it: when the finding says a rule is missing, wrong or only announced
(a comment or message claims an effect the code never performs), implement the rule in its new
place and prove it with a request, or leave the finding open.

Before:
```python
@app.route("/loans/<int:loan_id>/return", methods=["POST"])
def return_loan(loan_id):
    loan = db.execute("SELECT * FROM loans WHERE id = " + str(loan_id)).fetchone()
    days_late = (date.today() - date.fromisoformat(loan["due_on"])).days
    fine = 0
    if days_late > 0:
        fine = min(days_late * 0.25, 12)          # business rule
    db.execute("UPDATE loans SET returned = 1 ...")
    print("notify next reader ...")               # side effect
    return jsonify({"fine": fine}), 200
```
After:
```python
# controllers/loan_controller.py
def return_loan(loan_id):
    result = lending_service.return_loan(loan_id)          # 404 raised inside (T-12)
    return jsonify(result), 200                            # same payload shape as before

# services/lending_service.py
def return_loan(loan_id):
    loan = loan_model.get_or_fail(loan_id)
    fine = loan.late_fine(today())                         # rule lives on the entity
    loan_model.mark_returned(loan_id, fine)                # atomic, see T-08
    mailer.notify_next_reader(loan.book_id)
    return {"fine": fine}
```
Node, same idea: a route handler that validates the body, looks up records, writes several rows and
calls an external system becomes a controller that validates and delegates to one service function,
which calls the models and the injected external client.

## T-07 Replace global state and hard-wired dependencies
**Fixes**: AP-08, AP-09.
**Steps**: for each module-level mutable, decide: delete (unused), make request-scoped (database
connection), or make an instance created once in the composition root and **passed in** (cache,
gateway client). Constructors/factories receive their collaborators.

Before (Python):
```python
_shared = None
def connection():
    global _shared
    if _shared is None:
        _shared = sqlite3.connect("app.db")
    return _shared
```
After:
```python
# database/connection.py
import sqlite3
from flask import g
from config.settings import Settings

def connection():
    if "db" not in g:
        g.db = sqlite3.connect(Settings.DATABASE_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(_exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()

# in create_app(): app.teardown_appcontext(close_db)
```
Before (Node):
```js
let lookups = {};
function remember(key, data) { lookups[key] = data; }
class Library { constructor() { this.db = openDatabase(); } }
```
After:
```js
class LendingService {
  constructor({ memberModel, loanModel, mailer, cache, logger }) { Object.assign(this, {
    memberModel, loanModel, mailer, cache, logger }); }
}
// app.js (composition root): new LendingService({ memberModel, ..., cache: new Map() })
```
If a "cache" is written and never read, delete it.

## T-08 Atomic writes and referential integrity
**Fixes**: AP-10.
**Steps**: wrap every multi-statement write in one transaction with rollback on any failure; replace
check-then-act with a conditional update and check the affected row count; enforce or emulate
foreign keys and cascade deletes inside the same transaction.

Before:
```python
if copies_available(book_id) < 1:                  # check
    return {"error": "..."}
cur.execute("INSERT INTO loans ...")               # act, later, with no rollback
cur.execute("UPDATE books SET copies_available = copies_available - 1 WHERE id = " + str(book_id))
db.commit()
```
After:
```python
def create(conn, member_id, book_id, due_on):
    with conn:                                     # commit on success, rollback on exception
        cur = conn.execute(
            "UPDATE books SET copies_available = copies_available - 1 "
            "WHERE id = ? AND copies_available >= 1", (book_id,))
        if cur.rowcount == 0:
            raise NoCopyAvailableError(book_id)    # rolls everything back
        return conn.execute(
            "INSERT INTO loans (member_id, book_id, due_on) VALUES (?, ?, ?)",
            (member_id, book_id, due_on)).lastrowid
```
Node (single connection, so serialize transactions):
```js
let queue = Promise.resolve();
function inTransaction(db, work) {
  const run = queue.then(async () => {
    await dbRun(db, 'BEGIN');
    try { const out = await work(); await dbRun(db, 'COMMIT'); return out; }
    catch (err) { await dbRun(db, 'ROLLBACK'); throw err; }
  });
  queue = run.catch(() => {});
  return run;
}
```
Deleting a parent: delete or detach its children in the same transaction (ORM:
`relationship(..., cascade="all, delete-orphan")`; SQL: `ON DELETE CASCADE` with
`PRAGMA foreign_keys = ON`).

## T-09 Flatten callback hell
**Fixes**: AP-11.
**Steps**: wrap the driver once in promise-returning helpers (`util.promisify` or a tiny wrapper);
rewrite flows with `async/await`; collect results with `Promise.all` instead of counters; let errors
propagate to the centralized handler through an async wrapper (Express 4 does not catch rejected
promises by itself).

Before:
```js
db.get(sqlBook, [bookId], (err, book) => {
  db.get(sqlMember, [memberCode], (err, member) => {
    db.run(sqlLoan, [member.id, book.id], function (err) {
      db.run(sqlAudit, [this.lastID, 'LOAN_CREATED'], (err) => res.json({ ok: true }));
    });
  });
});
```
After:
```js
// database/connection.js
const run = (db, sql, p = []) => new Promise((ok, ko) =>
  db.run(sql, p, function (err) { err ? ko(err) : ok({ lastID: this.lastID, changes: this.changes }); }));
const get = (db, sql, p = []) => new Promise((ok, ko) => db.get(sql, p, (e, r) => e ? ko(e) : ok(r)));
const all = (db, sql, p = []) => new Promise((ok, ko) => db.all(sql, p, (e, r) => e ? ko(e) : ok(r)));

// middlewares/asyncHandler.js
module.exports = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);

// service
async function lend(input) {
  const book = await bookModel.findById(input.bookId);
  if (!book) throw new HttpError(404, 'Book not found');
  const member = await memberModel.findByCode(input.memberCode);
  if (!member) throw new HttpError(404, 'Member not found');
  return inTransaction(db, async () => {
    const loan = await loanModel.create(member.id, book.id);
    await auditModel.record(loan.id, 'LOAN_CREATED');
    return loan;
  });
}
```

## T-10 Remove N+1 queries
**Fixes**: AP-13.
**Steps**: find queries inside loops and lazy relationship reads in loops; fetch everything the
response needs in one joined query (or eager-load), group in memory; collapse several `COUNT`s into
one aggregate with `GROUP BY` / conditional sums.

Before:
```python
for member in members:
    loans = conn.execute("SELECT * FROM loans WHERE member_id = " + str(member["id"])).fetchall()
    for loan in loans:
        title = conn.execute("SELECT title FROM books WHERE id = " + str(loan["book_id"])).fetchone()
```
After:
```python
rows = conn.execute("""
    SELECT m.id AS member_id, m.name, l.id AS loan_id, l.due_on, b.title
    FROM members m
    LEFT JOIN loans l ON l.member_id = m.id
    LEFT JOIN books b ON b.id = l.book_id
    ORDER BY m.id""").fetchall()
members = {}
for r in rows:
    member = members.setdefault(r["member_id"], {"id": r["member_id"], "name": r["name"], "loans": []})
    if r["loan_id"] is not None:
        member["loans"].append({"id": r["loan_id"], "title": r["title"], "due_on": r["due_on"]})
result = list(members.values())
```
SQLAlchemy: `select(Loan).options(selectinload(Loan.member), selectinload(Loan.book))`; counts per
group: `select(Loan.branch_id, func.count()).group_by(Loan.branch_id)`.
Node: the same single joined query through the promisified helper, then group the rows in memory.

## T-11 Extract duplicated logic
**Fixes**: AP-14.
**Steps**: pick the best existing copy (or the model method that already exists); put it in one
place (model method, serializer function, constants module); replace every copy; delete unused
duplicates.

Before:
```python
# repeated in several handlers
if m.joined_on and (today - m.joined_on).days > 365 and not m.suspended:
    data["renewal_due"] = True
else:
    data["renewal_due"] = False
```
After:
```python
# models/member.py (single source of truth)
def renewal_due(self, today):
    return bool(self.joined_on and (today - self.joined_on).days > MEMBERSHIP_DAYS
                and not self.suspended)

# views/serializers.py
def member_to_dict(member, today):
    data = member.to_dict()
    data["renewal_due"] = member.renewal_due(today)
    return data
```
Same for row-to-dict mapping (one `row_to_dict(row)` used by every query), validation chains shared
by create and update, and regexes/lists defined once.

## T-12 Centralized validation and error handling
**Fixes**: AP-15, AP-16, AP-18, AP-12 (leaks).
**Steps**: define domain exceptions (`ValidationError` 400, `NotFoundError` 404, `UnauthorizedError`
401, `ForbiddenError` 403, `ConflictError` 409); validators raise them; controllers contain no
try/except for normal failures; register one handler that maps exceptions to the project's existing
error envelope and logs unexpected errors (client sees a generic message). Keep the original key
name and message text. Check types, ranges and existence of every input; a missing or malformed JSON
body is a 400, not a crash.

Validate every input the same way, whether it arrives in the body, the query string or the path:
- **Presence is not truthiness.** Decide "was it sent?" by key presence or `is None`, never by
  `if value:`; `0`, `false`, `""` and `[]` are values to validate, not absent fields.
- **Numbers**: reject booleans and numeric strings unless the original accepted them, reject
  non-finite values (`NaN`, `Infinity`), and bound every number to what the storage and the domain
  can hold (an integer id beyond 64 bits is a 400 or a 404, never a driver error). Parse a JSON
  body so that non-standard constants are refused.
- **Text**: require a string, bound its length by the column that stores it, and reject text that
  cannot be encoded.
- **References**: an id that points to no record is a 400 or 404 before any write; an update or
  delete of a record that does not exist is a 404, not a success message.
- **Errors raised by the framework itself** (unknown path, unsupported method, unparseable id)
  go through the same handler and leave in the same envelope.
After applying, run the hostile-input probe of the validation phase: no input may produce a 5xx.

Before:
```python
def create_book():
    try:
        data = request.get_json()
        if data["pages"] < 1:                      # TypeError if pages is a string -> 500
            return jsonify({"error": "Invalid page count"}), 400
        ...
    except Exception as e:
        return jsonify({"error": str(e)}), 500      # leaks internals
```
After:
```python
# middlewares/error_handler.py
from werkzeug.exceptions import HTTPException

class AppError(Exception):
    status = 500
class ValidationError(AppError): status = 400
class NotFoundError(AppError):   status = 404

def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err):
        return jsonify({"error": str(err), "success": False}), err.status

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        if isinstance(err, HTTPException):         # 404, 405, 400 from the framework: same envelope
            return jsonify({"error": err.name, "success": False}), err.code
        app.logger.exception("Unhandled error")
        return jsonify({"error": "Internal server error", "success": False}), 500

# controllers/validators.py
def number_field(data, key, minimum=None, maximum=MAX_STORABLE_NUMBER):
    value = data.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValidationError(f"{key} must be a number")       # reuse the project's own message
    if (minimum is not None and value < minimum) or value > maximum:
        raise ValidationError(f"{key} is out of range")
    return value

def text_field(data, key, max_length):
    value = data.get(key)
    if not isinstance(value, str) or not value.strip() or len(value) > max_length:
        raise ValidationError(f"{key} is invalid")
    value.encode("utf-8")                                      # UnicodeEncodeError -> mapped to 400
    return value
```
Node:
```js
class HttpError extends Error { constructor(status, message) { super(message); this.status = status; } }

module.exports = (err, req, res, next) => {            // 4 arguments: error middleware
  const status = err.status || 500;
  if (status >= 500) logger.error('Unhandled error', { message: err.message });
  res.status(status).json({ error: status >= 500 ? 'Internal server error' : err.message });
};
```
Register a last middleware for unknown routes that answers 404 in the same JSON envelope, and make
sure body-parser errors (malformed JSON) reach the error middleware as a 400.

## T-13 Modernize deprecated APIs
**Fixes**: AP-17.
**Steps**: for each finding replace the call with the equivalent from the catalog table; keep value
semantics identical (see the naive-UTC note); rerun the app to be sure no warning remains.

Before / After (Python, SQLAlchemy 2.x):
```python
loan = Loan.query.get(loan_id)                             # legacy Query.get
borrowed_at = db.Column(db.DateTime, default=datetime.utcnow)  # deprecated since Python 3.12
```
```python
# utils/time.py
from datetime import datetime, timezone
def utc_now():
    """Naive UTC datetime: the value utcnow() returned, without the deprecated call.
    Naive values keep comparisons valid against rows already stored without timezone."""
    return datetime.now(timezone.utc).replace(tzinfo=None)

loan = db.session.get(Loan, loan_id)
borrowed_at = db.Column(db.DateTime, default=utc_now)
```
Node:
```js
const buf = new Buffer(str);          // Buffer() deprecated
app.use(bodyParser.json());           // standalone body-parser on Express >= 4.16
```
```js
const buf = Buffer.from(str);
app.use(express.json());
```

## T-14 Constants, naming, logging and dead code
**Fixes**: AP-19, AP-20, AP-21, AP-22.
**Steps**: replace business literals with named constants (config or a constants module) used in one
place; rename cryptic identifiers to intent-revealing names (update every reference); replace
`print`/`console.log` with a logger (levels, no sensitive data); delete unused imports, functions,
constants and manifest dependencies **after** proving by search that nothing references them. When
the refactor is finished, search again: every symbol the audit named as unused must now be either
called or gone, and anything you added and never call is dead code too.

Before:
```python
if days_late > 28: fine = 12
elif days_late > 7: fine = days_late * 0.4
print("reminder: loan " + str(loan_id))
```
After:
```python
# config/constants.py
FINE_CAP = 12
FINE_CAP_AFTER_DAYS = 28
FINE_GRACE_DAYS = 7
FINE_PER_DAY = 0.4
LOAN_STATES = ("open", "returned", "lost")

def late_fine(days_late):
    if days_late > FINE_CAP_AFTER_DAYS:
        return FINE_CAP
    return days_late * FINE_PER_DAY if days_late > FINE_GRACE_DAYS else 0

import logging
logger = logging.getLogger(__name__)
logger.info("Reminder sent for loan %s", loan_id)
```
Node: `const logger = require('./logger')` wrapping `console` with levels, or the project's logger.
Naming: `x, t, q2, tmp` -> names that say what the value is (`title`, `dueOn`, `copiesLeft`).
