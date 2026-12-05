# MVC architecture guidelines (Phase 3 target)

The target is Model-View-Controller adapted to a backend API: the **View** is the HTTP-facing layer
(routes plus response shaping). Names of folders follow the stack's conventions; **roles** are what
matter.

## 1. Layers and responsibilities

| Layer | Owns | Must NOT contain |
|---|---|---|
| **Config** | One module that reads settings (env vars with safe defaults): secrets, ports, database location, debug flag, CORS origins, business constants. | Secrets as literals, logic, I/O |
| **Models** | Entities and persistence: queries (parameterized/ORM), mapping rows to domain objects/dicts, domain invariants and rules that belong to one entity (derived flags, calculation rules, state validity). | HTTP objects (request/response), status codes, template/JSON envelopes |
| **Views / Routes** | URL + HTTP method -> controller function mapping; request/response shaping (serialization, envelopes); route grouping (blueprints/routers). | Business rules, SQL/ORM calls, validation chains |
| **Controllers** | Application flow per use case: read input, validate, call models/services, translate the result or a domain error into the HTTP response. | SQL, schema knowledge, long calculations, global state |
| **Services** *(optional)* | Orchestration across several models, or an external side effect (third-party API, messaging, assembling an aggregate view). Called by controllers. | HTTP concerns |
| **Middleware / error handling** | One centralized error handler, domain exceptions, auth guards, request logging. | Per-route try/except copies |
| **Entry point (composition root)** | Create the app, load config, initialize the database, register middleware and routes, wire dependencies, start the server. | Handlers, queries, business rules |

Add a **Services** layer only when a use case spans several models or has external side effects.
Do not create empty layers or one-line pass-through classes.

## 2. Dependency direction

```
Entry point -> Views/Routes -> Controllers -> (Services) -> Models -> Database
                    Config is read by the entry point and injected downward
```

- A layer may call only the layer on its right. Never the reverse, never skipping from Views to
  Models for logic.
- No import cycles. No layer imports the entry point.
- Collaborators (database handle, gateway client, config) are passed in (constructor, factory
  argument, application context), not created inside business code.
- Cross-cutting pieces (error classes, logger, constants) live in a neutral module that every layer
  may import.

## 3. Target layout by stack

Keep the original entry-point path so the documented run command still works.

### Python / Flask (application factory)

```
<project>/
├── app.py                    # entry point: create_app() + run (python app.py keeps working)
├── config/settings.py        # Settings read from environment
├── database/                 # connection per request, schema init, seed
│   └── connection.py
├── models/                   # one file per entity (+ __init__.py)
├── services/                 # only where needed (orchestration, external calls, aggregates)
├── controllers/              # one file per resource
├── views/                    # route registration (Blueprints) + serializers
│   └── routes.py
├── middlewares/error_handler.py
└── utils/                    # small, used helpers only
```

### Node.js / Express

```
<project>/
├── src/
│   ├── app.js                # entry point: composition root, listens (npm start keeps working)
│   ├── config/index.js       # settings from process.env
│   ├── database/connection.js# connection, schema, seed, promisified helpers, transaction helper
│   ├── models/               # one file per entity
│   ├── services/             # orchestration, external clients, aggregates
│   ├── controllers/          # one file per resource
│   ├── routes/               # express.Router per resource, mounted in app.js
│   └── middlewares/          # error handler, async wrapper, auth guard
└── package.json              # scripts.start unchanged
```

### Other stacks

Map the same roles onto the stack's idioms: Spring Boot (`@RestController` = controller, `@Service`,
`@Repository`/entity = model, `@ControllerAdvice` = error handling, `@ConfigurationProperties` =
config); Django (`urls.py` = views/routes, `views.py` = controllers, `models.py`, `middleware.py`,
`settings.py` from env); Laravel, Rails, ASP.NET likewise. Do not impose a foreign folder scheme on a
framework that already prescribes one.

## 4. Adapting to what already exists

Run the target against the layers found in Phase 1:

| Situation | Action |
|---|---|
| Monolith (one or few files) | Create all layers; split by responsibility, then by resource/entity. |
| God class | Split the class by responsibility (schema, routes, use cases, reports); the class disappears. |
| Already has some layer folders | Keep correct folders and names. Add what is missing (typically `controllers/`, `config/`, `middlewares/`). Slim routes to routing only. Move logic from routes to controllers/services/models. Wire or delete unused services/helpers. |
| Layers exist but are polluted | Fix the pollution (queries in routes, rules in controllers) instead of renaming files. |

Rule of thumb: the diff should be as small as the target allows. Do not move or rename a file that
already satisfies its role.

## 5. Behavior-preservation contract

Refactoring must not change what clients observe.

**Must stay identical**: route paths and methods; status codes for success and for each existing
failure; success payload shape (keys, nesting, value types); headers that matter (content type);
run command and default port; seed data and credentials needed to try the app.

**Allowed, and always listed under "Behavior changes"** (each one removes a flaw from the audit):

1. Secrets, password hashes and sensitive personal or payment data removed from responses and logs.
2. Privileged/destructive endpoints are now guarded (they still respond: 401/403). **Guard by
   effect, not by URL.** Take the `Impact` of each AP-04 finding and guard every route through
   which that impact can be produced: every route the finding names or whose lines it cites, and
   every other route with the same effect (a per-record read of data whose listing is guarded; an
   update that can overwrite, empty or detach what a guarded delete protects; another field of a
   guarded record). A route stays open only when no AP-04 impact can be produced through it:
   typically creating a new record with default privileges and reading data that is not about
   accounts and not the whole data set of other users. The mechanism depends on what the project
   already has:
   - **The project has a login that issues a token**: the guard validates that token (signature
     and expiry) and reads the account from the database, never from the client (T-04, session
     variant). Missing or invalid token: 401; valid token without the required role: 403. Three
     levels: routes that destroy data, run raw statements, assign roles or expose every account
     require the **privileged role**; routes that change or remove existing records, or read
     account data, require at least a **valid session**; **every update of an existing user
     account** (any field) requires the account's own session or the privileged role. Otherwise
     an anonymous caller resets the admin's password, logs in and escalates, and a guard on the
     role field is worthless.
   - **The project has no login**: the admin-token header guard of T-04 on every route selected
     above.
   Never go beyond that: no registration flows, refresh tokens or server-side sessions, and no
   per-record ownership checks on resources other than the user account itself. That would be a
   new auth system. If part of an AP-04 impact stays reachable because of this limit (for example
   any logged-in account can still change a record created by another), AP-04 is reported as
   **remaining** with that sentence, never as resolved.
3. Password storage moves to a salted hash; seed users keep working with the same plaintext
   credentials.
4. Issued tokens become signed instead of guessable, expire, and stop working when the account
   they were issued for is deleted, disabled, recreated or has its password changed.
5. Error bodies no longer expose internal messages; they are normalized to one JSON envelope while
   keeping the project's existing key name, whatever it is, and its message text.
6. Safer defaults: debug off, loopback bind, CORS limited to configured origins, all configurable
   through the environment.
7. Input that previously crashed with a 500, or was silently accepted and corrupted data, is now
   rejected: malformed bodies, wrong types, non-finite or out-of-range numbers and over-long text
   return 400; references to missing records return 400 or 404; an operation on a record that does
   not exist returns 404 instead of reporting success; deleting a record that other rows depend on
   returns 409. A 5xx caused by client input always qualifies; any other change qualifies only
   when it fixes a defect named in the audit. Input the original accepted with a success status
   must keep working unless accepting it is itself the defect.
8. Unknown paths and unsupported methods answer in the same error envelope as every other error
   (status unchanged) instead of the framework's default page.
9. An effect the code announces but never performs (a comment, message or log line saying
   something happens that the code does not do) is implemented when a finding names it. If you do
   not implement it, that finding stays open.

Anything else that differs from the baseline is a regression to fix, not a change to report.

## 6. Dependencies and tooling

- Prefer the standard library and packages already in the manifest (for example Werkzeug ships with
  Flask; Node has `crypto.scrypt`). Add a dependency only when unavoidable, and update the manifest.
- Every package the code imports directly is declared in the manifest with a version, also when it
  arrives today as a dependency of another package.
- Keep the package manager and the run command. If new environment variables appear, document them
  in the project README and provide a `.env.example` with placeholder values (never real secrets).
  Say how the variables reach the process: only tell the user to copy the example to a `.env` file
  if the application really loads that file; otherwise show how to export them.

## 7. Naming and style

- Files: follow the stack (`snake_case.py`, `camelCase.js` or `kebab-case.js` consistent with the
  project). One entity or resource per file.
- Functions named for intent (`renew_loan`, `findByCode`); no abbreviations, no shadowed built-ins.
- Constants in the config or a constants module, not inline literals.
- Logging through the stack's logger with levels; no `print`/`console.log` for operational output.
- Keep the project's existing natural language for user-facing messages and domain words.

## 8. Done criteria for the structure

- [ ] Layers from section 1 exist wherever the project needs them; no empty ceremony.
- [ ] No SQL/ORM calls outside models (and the database module).
- [ ] No business rules in routes or controllers.
- [ ] Config module holds every setting; no secret literals remain.
- [ ] One centralized error handler; handlers do not repeat try/except.
- [ ] Single, clear entry point that only wires and starts.
- [ ] Original run command works; original routes respond.
