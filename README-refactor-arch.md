# refactor-arch — Automated Architectural Refactoring Skill

A Claude Code **Skill** (`refactor-arch`) that analyzes a backend codebase, audits it against an
anti-pattern catalog, asks for confirmation, refactors it to the **MVC** pattern and validates that
the application still boots and answers its endpoints. It is technology-agnostic and was exercised on
three legacy projects:

| # | Project | Stack | Domain |
|---|---|---|---|
| 1 | [`code-smells-project/`](code-smells-project) | Python / Flask | E-commerce API |
| 2 | [`ecommerce-api-legacy/`](ecommerce-api-legacy) | Node.js / Express | LMS API with checkout flow |
| 3 | [`task-manager-api/`](task-manager-api) | Python / Flask + SQLAlchemy | Task manager API |

The skill lives in `.claude/skills/refactor-arch/` inside each project (one source, three identical
copies). The audit reports produced by Phase 2 are in [`reports/`](reports). The raw evidence of the
runs (transcripts, original-code baselines, smoke-test specs and results, independent verification)
is in [`tmp/`](tmp).

> [`README.md`](README.md) keeps the challenge statement; only a pointer to this file was added at
> its top. This file documents the solution.

Contents: [Análise Manual](#análise-manual) · [Construção da Skill](#construção-da-skill) ·
[Resultados](#resultados) · [Como Executar](#como-executar)

---

## Análise Manual

Done by reading every source file **before** writing the skill, to learn which patterns the skill
has to detect. Severity scale: CRITICAL (security or total collapse of separation), HIGH (strong
MVC/SOLID violation or data-integrity risk), MEDIUM (duplication, N+1, missing validation,
deprecated APIs), LOW (readability). Line numbers are exact.

### Project 1 — `code-smells-project` (Python/Flask)

| # | Severity | Location | Problem | Why it matters |
|---|---|---|---|---|
| 1 | CRITICAL | `app.py:7`, `controllers.py:289` | Hardcoded `SECRET_KEY`, and `/health` echoes it in its JSON. | Anyone with the repo, or anyone who calls `/health`, holds the signing key; rotating it needs a code change. |
| 2 | CRITICAL | `models.py:28, 47-50, 57-61, 109-111, 291-297` (and every other query in the file) | SQL built by string concatenation, including the login query. | `' OR '1'='1` logs in without a password; search and CRUD routes allow reading or destroying any table. |
| 3 | CRITICAL | `app.py:47-78` | `/admin/reset-db` and `/admin/query` have no authentication; the second executes SQL sent by the client. | Any anonymous caller can dump or wipe the database. |
| 4 | CRITICAL | `database.py:75-79`, `models.py:83, 99, 110`, `controllers.py:130-132` | Passwords stored and compared in plaintext, and returned by `GET /usuarios`. | One request leaks every credential. |
| 5 | CRITICAL | `models.py:1-314`, `app.py:47-78`, `controllers.py:264-292` | God module: `models.py` mixes queries, business rules and serialization for four domains; the entry file and a controller also run SQL. | Nothing can be tested in isolation; every change touches everything. |
| 6 | HIGH | `models.py:256-262, 133-169`, `controllers.py:208-210, 247-250` | Business rules (volume discount, order flow, notifications) sit in the data layer and in controllers. | Rules cannot be reused or unit-tested without HTTP or a database. |
| 7 | HIGH | `models.py:133-169` | Order creation is not atomic: stock is checked, then decremented in other statements, with no rollback. | On the shared connection a failure leaves pending writes that the next request commits; concurrent orders can oversell. |
| 8 | HIGH | `database.py:4-10` | Global mutable connection shared across threads (`check_same_thread=False`) with a hardcoded path. | Hidden coupling and race conditions between requests. |
| 9 | HIGH | `app.py:8, 9, 88` | `debug=True`, bound to `0.0.0.0`, CORS open to all. | The Werkzeug debugger is reachable from the network (remote code execution). |
| 10 | MEDIUM | `models.py:171-233` | N+1: one query for items per order and one for the product name per item. | Latency grows linearly with orders and items. |
| 11 | MEDIUM | `models.py:12-21, 31-40, 304-313, 178-199, 211-231`, `controllers.py:24-62` vs `64-96` | Row-to-dict mapping and the validation chain are copy-pasted. | Fixes must be applied several times and copies drift apart. |
| 12 | MEDIUM | `controllers.py:43-46, 118-121, 169-171, 239-243` | Weak validation: `preco < 0` on a string raises, `float()` errors surface as 500, `login` crashes on a non-JSON body, unknown order ids are "updated". | Bad input produces 500s or silent no-ops. |
| 13 | MEDIUM | `controllers.py:10-12` (repeated in every handler) | Per-handler `try/except Exception` returning `str(e)`; no central error handler. | Leaks internals and gives inconsistent failure handling. |
| 14 | LOW | `models.py:257-262`, `controllers.py:47-52, 242` | Magic numbers and strings (thresholds 10000/5000/1000, rates 0.1/0.05/0.02, category and status lists). | The meaning is invisible and changes touch several places. |
| 15 | LOW | `controllers.py:8, 57, 106, 208-210, 248`, `app.py:56, 83-86` | `print()` used as logging, including simulated e-mail/SMS/push. | No levels, noisy output, no real notification boundary. |
| 16 | LOW | `controllers.py:14, 56, 64`, `models.py:187-191`, `models.py:2`, `database.py:2` | `id` shadows a built-in, `cursor2/cursor3`, unused imports (`sqlite3`, `os`). | Readability and dead code. |

### Project 2 — `ecommerce-api-legacy` (Node.js/Express)

| # | Severity | Location | Problem | Why it matters |
|---|---|---|---|---|
| 1 | CRITICAL | `utils.js:2-5` | DB user and password, a live payment-gateway key (`pk_live_...`) and SMTP user are hardcoded in a utils file. | Production credentials in version control. |
| 2 | CRITICAL | `AppManager.js:45` | Every checkout logs the full card number and the gateway key. | Card data in logs is a PCI violation and a leak by design. |
| 3 | CRITICAL | `utils.js:17-23`, `AppManager.js:18, 68` | `badCrypto` is not a hash (base64 repeated and cut to 10 characters); default password `"123456"`; seed password in plaintext. | Passwords are trivially recoverable or guessable. |
| 4 | CRITICAL | `AppManager.js:4-139` | God class: schema, seed, routing, checkout, payment, reporting and deletion in one class. | Untestable, no separation of responsibilities. |
| 5 | CRITICAL | `AppManager.js:80-137` | `/api/admin/financial-report` and `DELETE /api/users/:id` are open to anyone. | Financial data disclosure and unauthenticated deletion. |
| 6 | HIGH | `AppManager.js:28-78` | Checkout business logic (payment decision `cc.startsWith("4")`, user creation, enrollment) inside the route handler. | Cannot be reused or tested without HTTP. |
| 7 | HIGH | `AppManager.js:37-77, 83-128` | Callback hell, up to six levels, with manual completion counters. | Easy to answer twice or never; hard to extend. |
| 8 | HIGH | `AppManager.js:50-63, 131-137` | Checkout is not transactional; deleting a user leaves orphan enrollments and payments (the response text admits it). | Inconsistent data after any failure. |
| 9 | HIGH | `utils.js:9-15, 25`, `AppManager.js:7, 59` | Global mutable cache and counter; the database is created inside the constructor. | Hidden state, no dependency injection. |
| 10 | MEDIUM | `AppManager.js:83-128` | N+1 in the financial report (per course, per enrollment: user and payment queries); `err` ignored at 92/104/106. | Slow report that crashes on a database error. |
| 11 | MEDIUM | `AppManager.js:35` (plain-text errors at 38, 41, 48, 51, 55, 70, 84, 135 vs JSON at 60) | Presence-only validation and mixed plain-text/JSON responses. | Clients need per-route parsing; bad data gets in. |
| 12 | MEDIUM | `AppManager.js:57-60, 133-136` | Callback errors ignored (audit log insert, delete). | Failures are silent. |
| 13 | LOW | `AppManager.js:29-33`, `utils.js:12-23` | Cryptic names (`u, e, p, cid, cc`, `badCrypto`). | Slows every reader. |
| 14 | LOW | `utils.js:19, 22`, `AppManager.js:46, 108` | Magic numbers and strings (`10000`, `substring(0, 10)`, `"4"`, `"PAID"`). | Meaning hidden in literals. |
| 15 | LOW | `utils.js:10`, `AppManager.js:2`, `utils.js:3-5` | Dead code: `totalRevenue`, unused imports and config fields. | Noise and false reuse. |

No deprecated APIs were found in this project (it already uses `express.json()` and `Buffer.from`).

### Project 3 — `task-manager-api` (Python/Flask + SQLAlchemy, partially layered)

| # | Severity | Location | Problem | Why it matters |
|---|---|---|---|---|
| 1 | CRITICAL | `app.py:13`, `services/notification_service.py:9-10` | Hardcoded secret key and SMTP credentials. | Secrets in version control. |
| 2 | CRITICAL | `models/user.py:29, 32, 21` | Passwords hashed with unsalted MD5, and the hash is returned in every user response. | Hashes are cracked in seconds and leak through the API. |
| 3 | CRITICAL | `routes/user_routes.py:119-122, 134-151, 210` | No authentication or authorization anywhere: anyone can set `role` to `admin` or delete users; `/login` returns the forgeable token `fake-jwt-token-<id>`. | Complete privilege escalation. |
| 4 | HIGH | `routes/task_routes.py:11-63`, `routes/report_routes.py:12-101`, `routes/user_routes.py:134-151` | Fat routes: serialization, overdue rules, report math and cascade deletes live in the route layer; there is no controller layer and `NotificationService` is never used. | Layers exist as folders but not as responsibilities. |
| 5 | HIGH | `app.py:15, 34` | `debug=True`, bound to `0.0.0.0`, CORS open to all. | Debugger reachable from the network. |
| 6 | MEDIUM | `routes/task_routes.py:41-57`, `routes/user_routes.py:22`, `routes/report_routes.py:55-68, 163` | N+1: user and category fetched per task, `len(u.tasks)` per user, per-user and per-category queries. | Query count grows with data. |
| 7 | MEDIUM | `routes/task_routes.py:30-39, 71-80, 283-287`, `routes/user_routes.py:171-180`, `routes/report_routes.py:34-43, 132-135` | The overdue rule is copied six times although `Task.is_overdue` exists (`models/task.py:50-60`); task serialization and the e-mail regex are duplicated too. | Rules drift apart; helpers exist but are ignored. |
| 8 | MEDIUM | `Query.get` at `task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227` (and in the other routes); `datetime.utcnow()` at `models/task.py:15-16, 52`, `task_routes.py:31`, `notification_service.py:35` | Deprecated APIs: legacy `Query.get` (SQLAlchemy 2.x) and `datetime.utcnow()` (deprecated since Python 3.12). | Warnings today, breakage on upgrade. |
| 9 | MEDIUM | `task_routes.py:62, 137, 204, 236`, `user_routes.py:130, 149`, `report_routes.py:186, 207, 221`; validation at `task_routes.py:113, 182, 261, 264`, `report_routes.py:196-197` | Bare `except:` clauses and unchecked types (`priority < 1` on a string, `int()` on query params, `data` possibly `None`). | Errors are swallowed and bad input becomes a 500. |
| 10 | LOW | `app.py:7`, `task_routes.py:7`, `user_routes.py:6`, `report_routes.py:7-8`, `utils/helpers.py:2-7, 19-116` | Unused imports and dead helpers (`process_task_data`, `generate_id`, constants that nothing imports). | Noise and a false sense of reuse. |
| 11 | LOW | `task_routes.py:149, 153, 219, 234`, `user_routes.py:83, 89, 147` | `print()` as logging. | No levels or structure. |
| 12 | LOW | `task_routes.py:110, 177`, `user_routes.py:64, 71, 115, 120` | Magic numbers and strings (status and role lists, minimum password length 4, priority range 1-5). | Same literal in several places. |

---

## Construção da Skill

### Structure

```
.claude/skills/refactor-arch/
├── SKILL.md                      # the 3 phases, ground rules, the confirmation gate
└── references/
    ├── project-analysis.md       # language / framework / database / architecture heuristics
    ├── anti-patterns-catalog.md  # 22 anti-patterns, signals, severities, deprecated-API table
    ├── report-template.md        # exact output of phases 1, 2 and 3
    ├── mvc-guidelines.md         # target layers, dependency rule, behavior-preservation contract
    └── refactoring-playbook.md   # 14 transformations with before/after code
```

### Design decisions

- **`SKILL.md` is the procedure, `references/` is the knowledge.** `SKILL.md` says what to do and in
  which order; each reference is read in full at the start of the phase that needs it. Phase 1 reads
  the analysis heuristics, Phase 2 the catalog and the template, Phase 3 the guidelines and the
  playbook. The context stays small and each phase can be audited on its own.
- **Evidence rule.** A finding needs a file and line numbers verified by reading those lines.
  Repeated occurrences of one root cause are merged into one finding that lists every location.
- **Phases 1 and 2 are read-only, and the gate is enforced twice.** `SKILL.md` forbids edits before
  the answer, and in my runs only read tools were pre-approved for that session. The Phase 2 report
  ends with `Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]` and the turn stops there.
- **Phase 3 has a safety net.** Before touching code the skill records a baseline of the original
  app (status code and top-level JSON keys per route), then refactors, boots the result, replays the
  same requests and diffs. Every difference is either fixed or listed under "Behavior changes".
- **Resolved means the impact is gone.** Every finding carries an `Impact` line. After refactoring,
  the skill turns each impact into a concrete check and runs it against the refactored app, also
  through other routes, fields and callers than the ones it fixed. A finding whose impact can still
  be produced goes under "Remaining", even when leaving it open is a scope decision. This rule
  exists because earlier versions reported findings as resolved after only checking that the app
  booted and the routes answered (see the challenges below).
- **Hostile-input probe.** Every input of every route receives wrong types, booleans, empty values,
  zero, negatives, integers beyond 64 bits, non-finite numbers, over-long and undecodable text and
  missing references. No response may be a 5xx and no corrupted value may be stored.
- **Behavior-preservation contract** (`mvc-guidelines.md`, section 5). Routes, methods, success
  status codes, success payloads and the run command stay identical. An allow-list covers the changes
  that fix an audited defect (secrets out of responses, guards, hashed passwords, signed tokens, one
  JSON error envelope, safer defaults, rejecting input that crashed or corrupted data). Anything else
  that differs is a regression to fix.
- **Guard by effect, not by URL.** For unprotected endpoints the skill guards every route through
  which a finding's impact can be produced, not only the route the finding names. With a login it
  uses three levels (privileged role, valid session, the account's own session); without a login,
  an admin token header. It does not build a new auth system (no ownership checks on resources
  other than the user account), and what stays reachable because of that limit is reported as
  remaining.
- **Execution order** (`refactoring-playbook.md`): config, mechanical modernization, data access
  (queries, credentials, transactions, N+1), layer split and injection, logic out of controllers,
  validation and error handling, guards, entry-point wiring, cleanup. Each step leaves the app
  runnable.

### Anti-patterns in the catalog and why

22 entries, each with detection signals, why it matters and the playbook transformation that fixes it.
I started from the manual analysis (the patterns that recurred in the three projects) and completed
the list with the usual suspects of each severity.

| Severity | Entries | Why they sit there |
|---|---|---|
| CRITICAL (5) | AP-01 hardcoded secrets, AP-02 SQL injection, AP-03 insecure credential storage/exposure, AP-04 unprotected privileged endpoints, AP-05 God class/module | The scale's definition: exposed data, injection, and total collapse of separation of responsibilities. |
| HIGH (7) | AP-06 logic in controllers, AP-07 data access outside models, AP-08 global mutable state, AP-09 tight coupling/no DI, AP-10 non-atomic writes and missing integrity, AP-11 callback hell, AP-12 insecure runtime config | Strong MVC/SOLID violations and data-integrity risks that make maintenance and tests very hard. |
| MEDIUM (6) | AP-13 N+1, AP-14 duplication, AP-15 weak validation, AP-16 fragmented error handling, AP-17 deprecated APIs, AP-18 inconsistent response contract | Standardization, duplication, moderate performance and upgrade risk. |
| LOW (4) | AP-19 magic numbers/strings, AP-20 poor naming, AP-21 print-style logging, AP-22 dead code and unused imports | Readability. |

**Deprecated APIs (AP-17)** has its own table: obsolete usage and modern equivalent for Python 3.12+,
SQLAlchemy 2.x / Flask-SQLAlchemy 3.x, Flask >= 2.3, Pydantic v2, Python stdlib, Node.js, Express,
JavaScript, Java and PHP. The skill reads the dependency manifest first, so it only reports what
applies to the detected versions. Result: none in projects 1 and 2, one finding in project 3 that
covers both obsolete APIs (`datetime.utcnow()` and `Model.query.get()`).

### How the skill stays technology-agnostic

- The catalog and the guidelines speak in **roles** (config, models, views/routes, controllers,
  services, middleware, entry point), never in file names. Section 3 of `mvc-guidelines.md` maps the
  roles to Flask, Express, Spring Boot and Django idioms and names Laravel, Rails and ASP.NET as
  following the same mapping.
- Detection uses **signals** written for several stacks (for example `execute("..." + x)`,
  `` `...${x}` ``, `.run("..." + x)` for SQL injection), always confirmed by reading the code.
- Phase 1 derives the stack, the route inventory, the entry point and the run command from the code,
  and Phase 3 builds its baseline from that inventory. No route, table or domain is hardcoded.
- The target layout adapts to what exists: a monolith gets all layers, a God class is split by
  responsibility, and a partially layered project keeps its correct folders and only gets what is
  missing.
- The playbook examples are written in Python or JavaScript (half of the 14 transformations show
  both languages, the other half one) and tell the agent to apply the same idea idiomatically in
  other stacks.
- **The skill contains nothing taken from the three target projects.** The playbook examples use a
  domain none of them has (a lending library: members, books, loans, fines), and the catalog
  describes each signal as a pattern instead of quoting a literal. `tmp/scan-skill.py` extracts
  every identifier, string and number from the original source of the three projects and lists the
  ones that also occur in the skill; what remains is generic vocabulary and framework API names.

**Limits of this claim.**

- The skill was exercised on Flask and Express only.
- It was developed against these three projects: each rule about guards, validation and honest
  reporting was added after a failure observed in one of them. No fourth, unseen project was used as
  a blind test, so generalization beyond these three is designed for but not demonstrated.
- Several generic rules exist because one of the projects had the flaw (a default password, a token
  built from an id, an effect announced but not performed). They are written as patterns, but their
  origin is these projects.

### Challenges and how they were solved

- **A finding reported as resolved that was not.** In an earlier submission, the guard for
  unprotected endpoints in project 3 only covered the `role` field of `PUT /users/<id>`. An
  anonymous caller could change the seed admin's password, log in as that admin and escalate, which
  is exactly the impact the AP-04 finding describes. I reproduced it against that code (anonymous
  `PUT /users/1` with a new password: 200; login with it: 200; `DELETE /users/3` with that token:
  200; output in `tmp/p3h-takeover.txt`). The cause was in the skill, in two places: the playbook treated account updates as
  "ordinary writes" outside the guard's scope, and Phase 3 counted a finding as resolved without
  re-testing its impact. Auditing the other results the same way showed the same class in all three
  projects: validation findings counted as resolved while `NaN`, `Infinity` or 70-bit integers
  still returned 500 or corrupted stored data; an effect the code only announced (returning stock
  when an order is cancelled) merely moved to another layer; data guarded on a listing route but
  readable per id. The skill now has the impact re-test, the hostile-input probe and the
  guard-by-effect rule described above, and it reports what it leaves open.
- **The guard has to match what the project already has.** An early run built Bearer authentication
  on every route of project 3, so I forbade login enforcement altogether. That overcorrected: the
  next run guarded destructive routes with a fixed header and ignored the project's own login. The
  playbook then gained a session variant (verify the login token, reload the user, check the role),
  and finally the guard-by-effect rule. The price of that last rule is visible in the results: many
  routes that were public now require credentials (see "Replay").
- **Examples that mirrored the targets.** The playbook examples were first modeled on the three
  projects. A first neutralization (`tmp/neutralize-examples.py`) only renamed domain words: the
  examples still carried project literals (a token prefix, a key prefix, discount tiers, messages)
  and the same scenarios. I rewrote every example in a different domain and replaced literals in the
  catalog by pattern descriptions, then re-ran all three projects from the original code.
- **Validation could have been a false positive.** Ports 3000 and 5000 were held by unrelated
  software on the machines used. `SKILL.md` says: check the port first, never send requests to a
  port you did not start a process on, and confirm the responder is your own process.
- **Security fixes versus "endpoints keep responding".** Privileged endpoints are guarded instead of
  deleted: they answer 401 or 403 without credentials and the original status with them. The raw-SQL
  endpoint also needs an explicit opt-in flag and accepts a single read-only `SELECT`. Seed users
  keep working because seed passwords are hashed on insert, and legacy plaintext or MD5 rows are
  upgraded.
- **The Phase 2 gate in a non-interactive run.** `claude -p` ends the turn at the `[y/n]` question;
  I resumed the session with `--continue` and the answer `y`. This is exactly how the gate works
  interactively.
- **Keeping my own instructions out of the skill runs.** The runs set
  `CLAUDE_CODE_DISABLE_CLAUDE_MDS=1` and `--setting-sources project,local`, so none of my own
  instruction files applied. The only extra input was a short appended prompt (`tmp/run-skill.sh`):
  dependencies are already installed, scratch copies go under `tmp/`, follow the skill exactly.
- **Every run produces different code.** Each iteration of the skill meant re-running the three
  projects from the original code and checking the result again. Earlier attempts are kept as
  evidence: `tmp/p1-run1/` and `tmp/p1-phase*.jsonl` (first), `tmp/p1b-*`, `tmp/p2-*`, `tmp/p3-*`
  (second), `tmp/attempt-2/` with `tmp/p?f-*` (Bearer authentication everywhere), `tmp/p?g-*` (shared
  admin header), `tmp/p3h-*` (session guard on the `role` field only), `tmp/p3i-*` (session guard on
  account updates), `tmp/p?j-*` (examples rewritten) and `tmp/p?k-*` (final).

---

## Resultados

All three projects were run through the real CLI (`claude -p "/refactor-arch"`, then
`claude -p --continue "y"`), from the original code of the first commit, with Claude Code 2.1.332
and model `claude-opus-5-5`. The transcripts of the final runs are `tmp/p1k-*`, `tmp/p2k-*` and
`tmp/p3k-*`. The numbers below come from those runs and from an independent verification of their
result (`tmp/verify-k/`).

### Audit summary

| Project | CRITICAL | HIGH | MEDIUM | LOW | Total | Resolved, as reported by the skill | Eliminated, as verified independently |
|---|---|---|---|---|---|---|---|
| 1 — code-smells-project | 5 | 6 | 5 | 4 | 20 | 19 of 20 (AP-03 remaining) | 17 fully, 3 partially |
| 2 — ecommerce-api-legacy | 4 | 8 | 4 | 4 | 20 | 20 of 20 | 17 fully, 3 partially |
| 3 — task-manager-api | 3 | 5 | 6 | 4 | 18 | 17 of 18 (AP-04 partly remaining) | 14 fully, 4 partially |

Full reports: [`reports/audit-project-1.md`](reports/audit-project-1.md),
[`reports/audit-project-2.md`](reports/audit-project-2.md),
[`reports/audit-project-3.md`](reports/audit-project-3.md) (verbatim Phase 2 output). The reports
cover the problems of the manual analysis and add others, for example the numeric `card` that
crashes the whole Node process (project 2) and the unused `marshmallow`, `requests` and
`python-dotenv` dependencies (project 3). The last column is explained under "Independent
verification".

### Before and after

**Project 1 — code-smells-project** (~780 lines in 4 files)

```
before                         after
├── app.py (config+routes+SQL) ├── app.py                  # create_app() composition root
├── controllers.py             ├── config/ {settings,constants}.py
├── models.py                  ├── database/connection.py  # per-request connection, transactions, schema, seed
├── database.py                ├── models/ {produto,usuario,pedido,sistema}.py
└── requirements.txt           ├── services/ {pedido,relatorio,notification}_service.py
                               ├── controllers/ {produto,usuario,pedido,relatorio,sistema}_controller.py + validators.py
                               ├── views/routes.py         # Blueprint, same 19 routes, access level per route
                               ├── middlewares/ {auth,error_handler}.py
                               ├── utils/errors.py
                               └── .env.example, README.md, requirements.txt
```

**Project 2 — ecommerce-api-legacy** (~180 lines in 3 files)

```
before                         after
src/                           src/
├── app.js                     ├── app.js                  # composition root
├── AppManager.js (God class)  ├── config/ {index,constants}.js
└── utils.js (config+cache)    ├── database/ {connection,schema}.js   # promise helpers, transactions, FKs, seed
                               ├── models/ {user,course,enrollment,payment,auditLog}Model.js
                               ├── services/ {checkoutService,financialReportService,paymentGateway}.js
                               ├── controllers/ {checkout,admin,user}Controller.js + validators.js
                               ├── routes/ {checkout,admin,user}Routes.js
                               ├── middlewares/ {asyncHandler,requireAdmin,jsonBody,errorHandler}.js
                               └── utils/ {errors,logger,password}.js
                               + .env.example, README.md, api.http (sends X-Admin-Token)
```

**Project 3 — task-manager-api** (~1160 lines in 15 files, already partially layered)

```
before                          after
├── app.py                      ├── app.py                   # create_app()
├── database.py                 ├── database.py              # kept: db instance, FK enforcement, commit helper
├── seed.py                     ├── seed.py                  # kept, same data and credentials
├── models/ {task,user,category}├── models/                  # kept, now own queries and rules
├── routes/ (fat routes)        ├── routes/ {task,user,category,report,system}_routes.py + serializers.py  # thin
├── services/notification (dead)├── services/report_service.py
├── utils/helpers.py (dead)     ├── config/ {settings,constants}.py   # new
                                ├── controllers/ {task,user,category,report}_controller.py + validators.py  # new
                                ├── middlewares/ {auth,error_handler}.py   # new
                                ├── utils/ {errors,time}.py
                                └── .env.example, README.md, requirements.txt (3 unused deps dropped)
```

### Validation checklist

Marks are mine, after checking the evidence. The same checklist was checked independently
(`tmp/verify-k/results/REPORT.md`, part 1).

| Check | Project 1 | Project 2 | Project 3 |
|---|---|---|---|
| **Phase 1** language detected | [x] Python 3.15 | [x] JavaScript (Node 24) | [x] Python 3.15 |
| framework detected | [x] Flask 3.1.1 | [x] Express ^4.18.2 | [x] Flask 3.0.0 |
| domain described | [x] Online store API | [x] LMS with checkout | [x] Task manager API |
| files analyzed match reality | [x] 4 | [x] 3 | [x] 15 |
| **Phase 2** follows the template | [x] | [x] | [x] (some fields span several lines) |
| findings have file and exact lines | [x] 20 references spot-checked | [x] 18 spot-checked | [x] 25 spot-checked |
| ordered CRITICAL to LOW | [x] | [x] | [x] |
| at least 5 findings | [x] 20 | [x] 20 | [x] 18 |
| at least 1 CRITICAL or HIGH | [x] 11 | [x] 12 | [x] 8 |
| deprecated-API detection included | [x] none applicable | [x] none applicable | [x] 1 finding, 2 APIs |
| pauses and asks before Phase 3 | [x] | [x] | [x] |
| **Phase 3** MVC directory structure | [x] | [x] | [x] |
| configuration in a config module | [x] | [x] | [x] |
| models abstract the data | [x] | [x] | [x] |
| views/routes separated | [x] | [x] | [x] |
| controllers hold the flow | [x] | [x] | [x] |
| centralized error handling | [x] | [x] | [x] |
| clear entry point | [x] `app.py` | [x] `src/app.js` | [x] `app.py` |
| application boots without errors | [x] | [x] | [x] |
| original endpoints respond | [x] 19/19 with credentials, 6/19 anonymously | [x] 3/3 with credentials, 1/3 anonymously | [x] 22/22 with credentials, 7/22 anonymously |

Evidence for the Phase 2 gate: the Phase 1-2 transcripts contain no file-modifying tool call and end
on the `[y/n]` line (followed by the template's closing code fence in projects 1 and 2), and
`git status` of the three projects was identical before and after those runs
(`tmp/pk-gate-status-before.txt`, `tmp/pk-gate-status-after.txt`). "No hardcoded" holds for application secrets; the demo passwords of the seed accounts are
still literals in the three projects (they are hashed on insert and are needed to try the apps).

Evidence for "boots without errors": each refactored project was copied to a clean directory, its
dependencies installed from its manifest in a fresh environment, and started following only its own
README (`tmp/verify-k/results/`).

### Replay: original code versus refactored code

The same request lists (`tmp/spec-p*.json`) were replayed against the original code
(`tmp/p*-before.json`) and against the refactored projects (`tmp/p*k-after.json`), comparing status
code and top-level JSON keys. The request lists are anonymous, except for three requests of
project 2 that send `X-Admin-Token` (the "after" server ran with `ADMIN_TOKEN` set); the project 3
list sends the same header on three requests, which that project ignores.

| Project | Requests | Identical | Differences | Unexplained | Routes that were public and now need credentials |
|---|---|---|---|---|---|
| 1 | 28 | 10 | 18 | 0 | 12 of 19 |
| 2 | 10 | 4 | 6 | 0 | 2 of 3 |
| 3 | 30 | 10 | 20 | 0 | 14 of 22 |

Every difference is listed under "Behavior changes" in that project's Phase 3 summary. Called with
credentials obtained the way each project's README describes, every original route answers with its
original success status (19/19, 3/3, 22/22); the key differences that remain are intended (the
password field removed from user payloads, secrets removed from `/health`, a success flag added to
error bodies).

**This is the main trade-off of the final result.** Guarding by effect closes most routes that
used to be public:

- project 1: `POST/PUT/DELETE /produtos`, `GET /usuarios`, `GET /usuarios/<id>`, `POST /pedidos`,
  `GET /pedidos`, `GET /pedidos/usuario/<id>`, `PUT /pedidos/<id>/status`, `GET /relatorios/vendas`,
  `POST /admin/query`, `POST /admin/reset-db`;
- project 2: `GET /api/admin/financial-report`, `DELETE /api/users/:id`; a checkout for an e-mail
  that already has an account also needs that account's password;
- project 3: `GET /tasks`, `GET /tasks/<id>`, `GET /tasks/search`, `PUT/DELETE /tasks/<id>`,
  `GET /users`, `GET/PUT/DELETE /users/<id>`, `GET /users/<id>/tasks`, `GET /reports/summary`,
  `GET /reports/user/<id>`, `PUT/DELETE /categories/<id>`.

An anonymous client of the original APIs gets 401 on those routes until it logs in (projects 1 and
3) or sends the admin token (project 2). Other differences: error bodies are JSON in one envelope;
malformed input that returned 500 returns 400; in project 3 the minimum password length for new
accounts went from 4 to 8 and creating a user with a role other than `user` needs an admin; in
project 1 there are new upper bounds on prices, stock, quantities and items per order; in project 2
a `c_id` written as `"01"` or `"1.0"` is now rejected. The last two are not in the skill's own list
of behavior changes; the verification found them.

### Independent verification

After the runs, two separate agents (fresh context, no access to my reasoning) checked the result. Their reports, scripts and server logs are in `tmp/verify-k/`.

- `tmp/verify-k/findings/REPORT.md`: for each of the 58 findings, an attempt to produce its impact
  against the refactored code on a live server.
- `tmp/verify-k/results/REPORT.md`: acceptance criteria, clean boot, replay, skill content, run
  statistics.

Result of the first one: no finding was left untouched, and no path from an anonymous caller to an
administrator was found in any project. 48 of 58 findings are fully eliminated; 10 are partial:

| Project | Finding | What is still possible | Reported by the skill as remaining? |
|---|---|---|---|
| 1 | AP-03 | The seed accounts' demo passwords are literals in the source (`admin123` is the default of `SEED_ADMIN_PASSWORD`). | Yes |
| 1 | AP-15/AP-16 | An admin with `ADMIN_SQL_ENABLED=1` gets a 500 from `/admin/query` with a `SELECT` that returns bytes. | No |
| 1 | AP-21 | The simulated e-mail/SMS/push notifications are still only log lines, now in a service. | No |
| 2 | AP-03/AP-01 | The seed account's demo password is a literal; with it, anyone can attach enrollments to that account. | No (mentioned as a note) |
| 2 | AP-18 | `DELETE /api/users/:id` answers success as plain text while everything else is JSON. | No |
| 2 | AP-15 | NUL characters are accepted in `usr` and `eml`. | No |
| 3 | AP-04 | Any account, including a self-registered one, can edit any task or category; tasks and categories can be created anonymously. A logged-in account can read every task through `GET /tasks` and `/tasks/search?user_id=`, although `/users/<id>/tasks` is restricted, and `GET /tasks` shows every user's id and name although `GET /users` is admin-only. | Yes for the writes, no for the reads |
| 3 | AP-03 | The seed passwords are literals and shorter than the application's own new minimum; one of them (`joao@email.com` / `1234`) is the admin account. | No |
| 3 | AP-14 | One hand-written task serializer still sits next to `Task.to_dict()`. | No |
| 3 | AP-15 | An e-mail with a trailing newline is accepted. | No |

So the skill's own count is close but not exact: it is right about project 1 apart from two minor
items, it should not have claimed 20 of 20 in project 2, and in project 3 the AP-03, AP-14 and
AP-15 residues are undeclared and its AP-04 "Remaining" text omits the read exposure. The problems that the same kind of verification had found in the previous run
(`tmp/p?j-*`) are fixed in this one: non-finite and out-of-range numbers, HTML for unknown routes,
success for a missing record, the cancelled order that did not return stock, a token that survived
its account, and per-id reads of guarded listings in project 1.

### Applications running after the refactoring

Boot logs of the clean-install check (`tmp/verify-k/results/p1.log`, `p2.log`, `p3.log`), trimmed:

```
# project 1
INFO __main__: Servidor iniciado em http://127.0.0.1:5411
 * Debug mode: off   * Running on http://127.0.0.1:5411

# project 2, started with npm start
{"level":"info","message":"Frankenstein LMS rodando na porta 5412...","host":"127.0.0.1"}

# project 3, after python seed.py ("3 usuários, 4 categorias, 10 tasks")
 * Debug mode: off   * Running on http://127.0.0.1:5413
```

The ports differ from the defaults (5000 and 3000) only because unrelated software holds those
ports on the machine used; the defaults in the code are unchanged.

### Run statistics

Reported by the CLI for the final runs (`tmp/p?k-*.jsonl`).

| Project | Phases 1-2 | Phase 3 |
|---|---|---|
| 1 | 17 turns, 119 s, USD 0.71 | 113 turns, 734 s, USD 5.32 |
| 2 | 19 turns, 111 s, USD 0.58 | 93 turns, 531 s, USD 3.75 |
| 3 | 28 turns, 174 s, USD 0.97 | 128 turns, 940 s, USD 6.64 |

Phase 3 now includes the impact re-test (77, 20 and 81 runtime checks) and the hostile-input probe
(629, 138 and 763 requests), which is why it takes longer than in earlier runs.

### Observations by stack

- **Python/Flask monolith (project 1).** The skill introduced an application factory, a per-request
  connection in `flask.g`, one Blueprint, domain exceptions with a single error handler, and a
  transaction with a conditional stock update (30 concurrent orders on a stock of 40 produced 20
  orders and no overselling). The project had a login that returned user data without a token; the
  skill made it issue a signed token and used it for the guards. Cancelling an order now returns
  the stock, which the original code only announced.
- **Node.js/Express God class (project 2).** The class disappeared. The result is a composition
  root, promisified database helpers with a serialized transaction helper, `async/await` services,
  an async handler wrapper feeding one error middleware, scrypt hashing and a constant-time admin
  guard. The project has no login, so the guard is an admin token header, and the checkout asks for
  the account's password when the e-mail already exists.
- **Partially layered Flask project (project 3).** The skill did not rename what was fine: `models/`,
  `routes/`, `database.py` and `seed.py` stayed. It added the missing layers (`controllers/`,
  `config/`, `middlewares/`), slimmed the routes to routing only, and removed the dead helpers, the
  unused `NotificationService` and three unused dependencies. This project already issued a login
  token, so the guards use it, signed and bound to the account's current password.
- **Same procedure, different idioms.** Report format, severity logic and validation procedure were
  the same on both stacks. What changed was the detected idiom (callbacks versus ORM, plain SQL
  versus SQLAlchemy) and the guard mechanism (token from the project's login versus admin header).

### Provenance and known limits

- **Skill version.** The three final runs used one skill. After the runs I made six small text
  edits to it, which are in the version of this repository: a line-number example in `report-template.md`
  that coincided with a file of project 1; four internal contradictions (a "residual risk" sentence
  in `T-04`, a `console.error` in a `T-12` example, the execution-order note, the wording of the
  stop instruction); and one naming signal in `AP-20`. None adds a rule; the `T-04` and `AP-20`
  edits align those passages with rules stated elsewhere in the skill. The projects were not re-run
  after these edits. The three skill folders are byte-identical (`diff -r`).
- **Baselines.** The original code of every project is in the first commit of the repository; my
  replays use a copy extracted from it (`tmp/baseline/`, where projects 2 and 3 got a different
  port, and project 3 also `debug` and `host`, so they could run next to the refactored code). The skill's own
  scratch copies were deleted by the skill at the end of each run, as `SKILL.md` instructs.
- **What is still open**, beyond the table above: projects 1 and 3 have no per-record ownership
  rules, project 2 has no authentication system (only the admin token and the per-account password
  on checkout), and the original placeholder secrets of project 2 are still readable in
  `tmp/baseline/` and in the first commit, because that is where the original code is kept.
- The skill was not tested on stacks other than Flask and Express, nor on a project it was not
  developed against.

---

## Como Executar

### Prerequisites

- Claude Code installed and logged in (final runs: 2.1.332). Gemini CLI or Codex would need the
  equivalent skill folder and invocation.
- Python 3.10+ with `venv` (final runs: 3.15), Node.js 20+ with `npm` (final runs: 24), `curl`.

Install the dependencies once:

```bash
cd code-smells-project && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && cd ..
cd task-manager-api && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && cd ..
cd ecommerce-api-legacy && npm install && cd ..
```

### Run the skill

The projects in this repository are already refactored. To run the skill on the original code, restore
a project from the first commit of the repository first (this brings back the original files; remove
the folders the refactoring created, or work in a fresh clone):

```bash
git checkout "$(git rev-list --max-parents=0 HEAD)" -- code-smells-project
```

Then, for each project (the skill folder is already inside it):

```bash
cd code-smells-project      # then ecommerce-api-legacy, then task-manager-api
claude "/refactor-arch"
```

The skill prints the Phase 1 summary and the Phase 2 report, then asks
`Proceed with refactoring (Phase 3)? [y/n]`. Answer `y` to run Phase 3.

To run it headless the way I did, use `tmp/run-skill.sh`, which adds the permission mode and the
allowed tools that a non-interactive Phase 3 needs in order to edit files:

```bash
bash tmp/run-skill.sh code-smells-project p1-phase12 '/refactor-arch' readonly        # phases 1-2, stops at the question
bash tmp/run-skill.sh code-smells-project p1-phase3 'y' edit continue                 # phase 3
```

### Validate that the refactoring worked

Boot each project with its original command. None of them loads a `.env` file: export the variables
(each project's README lists them).

```bash
# project 1: http://127.0.0.1:5000 (APP_PORT changes the port)
cd code-smells-project && .venv/bin/python app.py

# project 2: http://127.0.0.1:3000 (PORT changes the port); admin routes need ADMIN_TOKEN
cd ecommerce-api-legacy && ADMIN_TOKEN=secret npm start

# project 3: default port is also 5000, so use another one next to project 1; seed first
cd task-manager-api && .venv/bin/python seed.py && APP_PORT=5001 .venv/bin/python app.py
```

Credentials for the guarded routes:

- project 1: `POST /login` with `{"email": "admin@loja.com", "senha": "admin123"}` returns
  `dados.token`; send it as `Authorization: Bearer <token>`. `POST /admin/query` also needs
  `ADMIN_SQL_ENABLED=1`.
- project 2: send the header `X-Admin-Token` with the value of `ADMIN_TOKEN`.
- project 3: `POST /login` with `{"email": "joao@email.com", "password": "1234"}` returns `token`;
  send it as `Authorization: Bearer <token>`.

Quick manual checks:

```bash
curl -s http://127.0.0.1:5000/health                                  # project 1: no secret_key in the body
curl -s http://127.0.0.1:5000/produtos                                # project 1: public listing
curl -s -w ' %{http_code}\n' -X POST http://127.0.0.1:5000/admin/reset-db   # project 1: 401 without a token
curl -s -X POST http://127.0.0.1:3000/api/checkout -H 'Content-Type: application/json' \
  -d '{"usr":"Ana","eml":"ana@example.com","pwd":"x","c_id":2,"card":"4111222233334444"}'   # project 2
curl -s http://127.0.0.1:5001/tasks/stats                             # project 3: public
curl -s -w ' %{http_code}\n' http://127.0.0.1:5001/tasks              # project 3: 401 without a token
```

On macOS, port 5000 may be taken by the AirPlay receiver; set `APP_PORT` for project 1 as well.

For the before/after comparison, extract the original code and run the same request list on both:

```bash
mkdir -p tmp/baseline && git archive "$(git rev-list --max-parents=0 HEAD)" code-smells-project | tar -x -C tmp/baseline
python3 tmp/smoke.py run http://127.0.0.1:5000 tmp/spec-p1.json tmp/before.json   # server running the original
python3 tmp/smoke.py run http://127.0.0.1:5000 tmp/spec-p1.json tmp/after.json    # server running the refactored code
python3 tmp/smoke.py diff tmp/before.json tmp/after.json
```

`tmp/serve-and-smoke.sh` starts a server, replays a spec and stops it. The request lists carry no
login token, so the routes guarded by a session answer 401 in the "after" run; `tmp/verify-k/results/authrun.py` is the
script that repeated every route with credentials.
