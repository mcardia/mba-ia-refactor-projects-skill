================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0
Files:   15 analyzed | ~1,160 lines of code

## Summary
CRITICAL: 3 | HIGH: 5 | MEDIUM: 6 | LOW: 4

## Findings

### [CRITICAL] Hardcoded credentials and secrets (AP-01)
File: app.py:13, services/notification_service.py:7-10
Description: The Flask signing key is a literal (`app.config['SECRET_KEY'] = 'super-secret-key-123'`). The SMTP host, user and password (`'taskmanager@gmail.com'` / `'senha123'`) are also hardcoded in `NotificationService.__init__`.
Impact: Anyone who can read the repository can forge anything signed with the app key and log in to the mail account. Rotating either secret needs a code change and a redeploy.
Recommendation: Move all configuration to a `config` module that reads environment variables, with a random key per boot when none is set, and delete the literal credentials (playbook T-01).

### [CRITICAL] Insecure credential storage and exposure (AP-03)
File: models/user.py:21, models/user.py:27-32, routes/user_routes.py:33, routes/user_routes.py:83, routes/user_routes.py:85-86, routes/user_routes.py:129, routes/user_routes.py:209-210, routes/user_routes.py:64, routes/user_routes.py:115, seed.py:19, seed.py:26, seed.py:33
Description: Passwords are hashed with unsalted `hashlib.md5`. `User.to_dict()` includes `'password'`, so GET /users/<id>, POST /users, PUT /users/<id> and POST /login all return the hash. The login "token" is `'fake-jwt-token-' + str(user.id)`. The minimum password length is 4, the seed accounts use `'1234'`, `'abcd'` and `'pass'`, and user names are printed to stdout.
Impact: Any caller can collect every user's MD5 hash and reverse it with rainbow tables in seconds. Tokens are predictable for any user id. One leak exposes every account.
Recommendation: Hash with a salted KDF (`werkzeug.security.generate_password_hash` / `check_password_hash`, rehashing legacy MD5 on login), remove the password from every serializer, issue a signed token tied to the user, and raise the minimum length (playbook T-03).

### [CRITICAL] Unprotected privileged or destructive endpoints (AP-04)
File: routes/task_routes.py:11, 65, 85, 156, 225, 240, 273, routes/user_routes.py:10, 27, 42, 52, 71-78, 92, 114-125, 134, 153, 207-211, routes/report_routes.py:12, 103, 157, 167, 190, 211, models/user.py:12, 34-38
Description: The project has no authentication middleware. POST /login hands out a token that no route ever checks, and the `role` column (and `User.is_admin`) is never verified. Anyone can call PUT /users/<id> to change any account's `password`, `email`, `role` or `active`. POST /users accepts `role: "admin"` from anonymous callers. DELETE /users/<id>, DELETE/PUT /tasks/<id> and POST/PUT/DELETE /categories/<id> delete or overwrite data with no guard. GET /users, GET /users/<id>, GET /users/<id>/tasks, GET /reports/summary and GET /reports/user/<id> expose every account's email, role and activity. GET /tasks, /tasks/<id>, /tasks/search and /tasks/stats read all tasks anonymously.
Impact: An anonymous caller can take over the admin account (PUT its password, then log in), register themselves as admin, delete every user, task and category, and read every user's personal data.
Recommendation: The project already has a login, so validate the login token and the user's role on every route except `/`, `/health` and `/login`:
- Issue a signed, expiring token at login and reject it if the account is deleted or disabled, or its password has changed.
- Updates to a user account need that account's own session or the admin role.
- Only admins may change `role` and `active`, delete users or register non-`user` roles.
- Task writes need the owner or a privileged role.
- Category writes and cross-user reads/reports need admin/manager.
(playbook T-04)

### [HIGH] Business logic in the controller / route layer (AP-06)
File: routes/task_routes.py:11-63, 85-154, 156-223, 273-299, routes/user_routes.py:134-151, routes/report_routes.py:12-101, 103-155, 157-223
Description: The handlers compute overdue status, completion rates, per-status/priority aggregates and per-user productivity. They also run the full create/update validation chains and the cascade "delete user's tasks then user" workflow inline. `summary_report` alone is 90 lines. Category CRUD sits inside the reports blueprint. AP-05 is not raised because models and blueprints are already split, but `task_routes.py` (299 lines) mixes routing, validation, rules, persistence and formatting.
Impact: None of these rules can be reused or unit-tested without an HTTP request, and changing a rule means editing several handlers.
Recommendation: Move the rules into model methods and services (`task_service`, `report_service`), and keep handlers as thin controllers that parse, delegate and choose the status code (playbook T-06).

### [HIGH] Data access outside the model layer (AP-07)
File: routes/task_routes.py:14, 42, 51, 67, 117, 122, 147-148, 158, 188, 195, 218, 227, 232-233, 247-266, 275-281, routes/user_routes.py:12, 29, 35, 67, 81-82, 94, 109, 128, 136, 140-146, 155, 159, 197, routes/report_routes.py:15-30, 46-56, 105, 109, 159, 163, 183-184, 192, 205, 213, 218-219
Description: Every handler calls `Model.query...` and `db.session.add/delete/commit/rollback` directly.
Impact: Persistence details leak into the HTTP layer, so any schema or query change ripples through every route file.
Recommendation: Put the queries behind model/repository functions called by controllers or services (playbook T-05, T-06).

### [HIGH] Tight coupling and no dependency injection (AP-09)
File: app.py:9-16, app.py:30-31, seed.py:2, services/notification_service.py:5-10, 15
Description: The app object is a module-level global configured with a hardcoded DB URI and runs `db.create_all()` at import time, with no app factory. `seed.py` imports that global. `NotificationService` builds its own `smtplib.SMTP` from literal settings.
Impact: Tests and scripts can't use another database or a fake mail gateway. Importing `app` always creates or modifies `tasks.db` in the working directory.
Recommendation: Add a `create_app(config)` factory that reads config and initializes extensions, keep `app = create_app()` for the run command, and inject settings into services (playbook T-07).

### [HIGH] Non-atomic multi-step writes and missing referential integrity (AP-10)
File: routes/report_routes.py:211-223, routes/task_routes.py:116-124, 186-198, models/task.py:13-14, app.py:11
Description:
- DELETE /categories/<id> deletes the category and leaves its tasks pointing at a missing `category_id`.
- The foreign keys on `tasks.user_id` and `tasks.category_id` are declared, but SQLite never enforces them because `PRAGMA foreign_keys` is never turned on.
- The existence checks use `if user_id:`, so `0` or a non-integer id skips the check and is stored as is.
Impact: Orphan tasks reference deleted or non-existent categories and users, which corrupts reports and silently drops category names.
Recommendation: Enable `PRAGMA foreign_keys=ON` on connect, clear or cascade the child references in the same transaction when a category is deleted, and validate referenced ids by type before checking they exist (playbook T-08).

### [HIGH] Insecure runtime configuration (AP-12)
File: app.py:34, app.py:15
Description: The app runs with `app.run(debug=True, host='0.0.0.0', port=5000)` and `CORS(app)` allows every origin.
Impact: The Werkzeug debugger is reachable from the network, which allows remote code execution. Any website can call the API from a victim's browser.
Recommendation: Read DEBUG, HOST, PORT and allowed CORS origins from the environment, with safe defaults (debug off, 127.0.0.1) (playbook T-01, T-12).

### [MEDIUM] N+1 queries (AP-13)
File: routes/task_routes.py:41-57, routes/user_routes.py:22, routes/report_routes.py:15-28, 53-56, 159-164, routes/task_routes.py:275-281
Description:
- GET /tasks runs `User.query.get` and `Category.query.get` for each task.
- GET /users reads the lazy `u.tasks` relationship for each user.
- The summary report runs one query per user plus 12 separate COUNTs.
- Categories run one COUNT per category, and the stats route runs 5 COUNTs plus a full scan.
Impact: Query count grows linearly with rows, so latency and DB load climb as the data grows.
Recommendation: Use eager loading or join for names, and grouped aggregate queries (`GROUP BY status/priority/user_id/category_id`) (playbook T-10).

### [MEDIUM] Duplicated code (AP-14)
File: routes/task_routes.py:17-28, 30-39, 71-80, 92-124, 166-198, 283-287, 296, routes/user_routes.py:61, 106, 162-180, routes/report_routes.py:33-36, 67, 132-135, 151, models/task.py:39, 50-60, utils/helpers.py:21, 75, 110-111
Description:
- The overdue rule is copied 6 times, although `Task.is_overdue()` already exists.
- The task-to-dict mapping is re-implemented next to `Task.to_dict()`.
- The create and update task validation chains are duplicated.
- The email regex, the status list, the role list and the completion-rate formula each appear in several files.
Impact: Fixes must be applied in N places, and the copies drift: for example, the user-tasks listing omits `tags`/`user_id`.
Recommendation: Keep one implementation of each rule (model methods, a validators module, shared constants) and call it everywhere (playbook T-11).

### [MEDIUM] Missing or weak input validation (AP-15)
File: routes/task_routes.py:96-99, 113, 140-144, 166-171, 181-184, 209-213, 261, 264, routes/user_routes.py:61, 64, 102-103, 115, 124-125, routes/report_routes.py:173-180, 196-202
Description:
- `len(title)` and `priority < 1` run on values whose type is never checked, so `title: 123` or `priority: "x"` raises TypeError.
- `int(priority)` / `int(user_id)` run on raw query params.
- `re.match`/`len` run on a non-string email or password.
- `active`, `tags`, category `name`/`color` and user `name` are stored without type or length checks (`color` is `String(7)`).
- PUT /categories uses `data` without a `None` check.
Impact: Malformed input produces 500 responses, and wrongly typed or oversized values get stored, for example `name: null` or `tags: {...}`.
Recommendation: Add one validation module that checks type, range, length and format for every field, and return 400 in the error envelope (playbook T-12).

### [MEDIUM] Fragmented or unsafe error handling (AP-16)
File: routes/task_routes.py:13, 62-63, 137, 146-154, 204, 217-223, 236, routes/user_routes.py:80-90, 130, 149, routes/report_routes.py:182-188, 204-209, 221, app.py:9-34
Description: Each handler has its own `try`, and there are 9 bare `except:` clauses. `get_tasks` wraps the whole body and turns any bug into `{'error': 'Erro interno'}`. No `errorhandler` is registered.
Impact: Bugs are hidden, unhandled exceptions return Werkzeug HTML pages, and the same failure gets different responses on different routes.
Recommendation: Add centralized error handlers (an app error class, 404/405/415/500 handlers) and remove the per-handler bare excepts (playbook T-12).

### [MEDIUM] Deprecated or obsolete API usage (AP-17)
File:
- `datetime.utcnow`: models/category.py:11, models/task.py:15-16, 52, models/user.py:14, routes/task_routes.py:31, 72, 215, 285, routes/user_routes.py:172, routes/report_routes.py:35, 42, 45, 71, 133, services/notification_service.py:35, utils/helpers.py:38, seed.py:66-67, 69-70, 74
- `Model.query.get`: routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227, routes/user_routes.py:29, 94, 136, 155, routes/report_routes.py:105, 192, 213
Description: `datetime.utcnow()` and `default=datetime.utcnow` are deprecated since Python 3.12 (the runtime is 3.15). `Model.query.get(id)` is the legacy SQLAlchemy 1.x API (SQLAlchemy 2.1 is installed).
Impact: These calls emit deprecation warnings and will break when the APIs are removed.
Recommendation: Replace them with a `utcnow()` helper that returns `datetime.now(timezone.utc).replace(tzinfo=None)`, which keeps naive-UTC storage, and with `db.session.get(Model, id)` (playbook T-13).

### [MEDIUM] Inconsistent response contract (AP-18)
File: app.py:9-34, routes/task_routes.py:87, routes/user_routes.py:44, 98, 187, routes/report_routes.py:169, 196
Description: Application errors are JSON `{'error': ...}`. Framework errors come back as HTML: unknown paths (404), wrong methods (405), and `request.get_json()` on a non-JSON body (415 from Flask 3).
Impact: Clients have to parse two error formats, and the error contract can't be documented.
Recommendation: Return the same JSON error envelope for every error status through the centralized handlers, and parse bodies with `get_json(silent=True)` (playbook T-12).

### [LOW] Magic numbers and magic strings (AP-19)
File: routes/task_routes.py:32, 73, 96, 99, 110, 113, 167, 169, 177, 182, 276-279, 286, routes/user_routes.py:64, 71, 115, 120, 173, routes/report_routes.py:19-28, 36, 45, 49, 60, 120-129, 134, models/task.py:39, 46, 53
Description: The status literals (`'pending'`, `'done'`, ...), priority bounds `1`/`5`, title lengths `3`/`200`, password minimum `4`, the high-priority threshold `<= 2`, the 7-day window and the role list are literals repeated across files. The matching constants in `utils/helpers.py:110-116` are never used.
Impact: The meaning is invisible, and changing a rule needs edits in many places.
Recommendation: Use one constants module and reference it everywhere (playbook T-14).

### [LOW] Poor naming (AP-20)
File: routes/report_routes.py:24-28, 157-223, routes/task_routes.py:268, routes/user_routes.py:11, seed.py:78, utils/helpers.py:1-116
Description: There are numbered variables `p1..p5` and single-letter loop variables (`t`, `u`, `c`, `td`) in long handlers. Category CRUD lives in `report_routes.py` under `report_bp`. `utils/helpers.py` is a vague catch-all module.
Impact: Readers can't find category code or tell what each value means.
Recommendation: Use descriptive names, move categories into their own route/controller module, and name the helper modules by purpose (playbook T-14).

### [LOW] Print-style logging (AP-21)
File: routes/task_routes.py:149, 153, 219, 234, routes/user_routes.py:83, 89, 147, services/notification_service.py:21, 24, utils/helpers.py:39, 41
Description: Operational events and exception text go to `print()`, including user names and email addresses.
Impact: There are no levels or structure, and personal data leaks into stdout.
Recommendation: Use the `logging` module with levels and leave personal data out (playbook T-14).

### [LOW] Dead code and unused imports (AP-22)
File: app.py:7, routes/task_routes.py:7, routes/user_routes.py:6, routes/report_routes.py:7-8, models/task.py:3, 38-60, models/user.py:34-38, services/notification_service.py:1-48, utils/helpers.py:3-7, 19-116, requirements.txt:4-6
Description: These are never used:
- Imports: `os, sys, json` (app.py), `json, os, sys, time` (task_routes), `hashlib, json` (user_routes), `format_date, calculate_percentage, json` (report_routes), `json` (models/task.py).
- Model methods: `Task.validate_status`, `validate_priority`, `is_overdue` and `User.is_admin`.
- Modules: `NotificationService`, which no module imports, and 9 of the 10 helpers/constants in `utils/helpers.py`.
- Dependencies: `marshmallow`, `requests` and `python-dotenv`.
Impact: Noise, a false sense of reuse, and extra dependencies and attack surface.
Recommendation: Remove unused imports, packages and modules, or wire the useful helpers into the code path (playbook T-14).

================================
Total: 18 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
