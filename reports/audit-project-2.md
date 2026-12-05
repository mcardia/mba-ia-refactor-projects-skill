================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express 4
Files:   3 analyzed | ~180 lines of code

## Summary
CRITICAL: 4 | HIGH: 8 | MEDIUM: 4 | LOW: 4

## Findings

### [CRITICAL] Hardcoded credentials and secrets (AP-01)
File: src/utils.js:1-7
Description: The config object holds literals instead of environment reads: dbUser "admin_master", dbPass "senha_super_secreta_prod_123", paymentGatewayKey "pk_live_1234567890abcdef", smtpUser, port 3000.
Impact: Anyone with access to the repository gets the production DB password and the live payment gateway key. Rotating a key means changing code.
Recommendation: Move the config into a config module that reads environment variables, with no secret defaults, and document the variables (playbook T-01).

### [CRITICAL] Insecure credential storage and exposure (AP-03)
File: src/utils.js:17-23, src/AppManager.js:18, 45, 68
Description: badCrypto() is not a hash. It repeats the first 2 base64 characters of the password and keeps 10 characters, so the stored value depends only on the password's first ~1.5 bytes. The seed user's password '123' is stored in plaintext. When the client sends no pwd, the default password "123456" is used. console.log prints the full card number and the gateway key on every checkout.
Impact: The stored "hash" can be reversed trivially, and any two passwords that share their first characters collide. Card numbers (PCI data) and the live key end up in the logs. Accounts created without a password can be accessed with "123456".
Recommendation: Hash with salted scrypt from node:crypto, refuse a missing password, and never log card data or secrets (playbook T-03).

### [CRITICAL] Unprotected privileged or destructive endpoints (AP-04)
File: src/AppManager.js:80-129, 131-137, 40, 73-75
Description: DELETE /api/users/:id deletes any user and GET /api/admin/financial-report returns every student's name and paid amount, both with no authentication. The project has no login. POST /api/checkout finds an existing account by email alone (line 40) and enrolls it (line 74) without checking its password.
Impact: Any anonymous caller can delete every account (looping over ids) and read the whole financial and student list. Anyone can attach enrollments, payments and audit entries to another person's account just by knowing their email.
Recommendation: The project has no login, so guard the admin report and the user delete with an admin-token header middleware (secret from the environment, constant-time comparison). Require the account's password when checkout uses an existing email (playbook T-04).

### [CRITICAL] God class / God module (AP-05)
File: src/AppManager.js:1-141
Description: A single class opens the DB connection (7), creates the schema (12-16), seeds data (18-21), registers every route (25-138), runs every SQL statement, simulates the payment gateway (45-46) and builds the financial report.
Impact: No piece can be tested or changed on its own. Every change touches the one file.
Recommendation: Split into config, database, models, services, controllers, routes and middlewares (playbook T-05, T-06, T-07).

### [HIGH] Business logic in the controller / route layer (AP-06)
File: src/AppManager.js:28-78, 80-129
Description: The checkout handler (51 lines) decides the payment status (`cc.startsWith("4")`, line 46), creates users and writes the enrollment, payment and audit records. The report handler adds up revenue (line 109) and builds the per-course structure.
Impact: The checkout and reporting rules can only be exercised through HTTP, and they cannot be reused.
Recommendation: Move them to a checkout service, a report service and a payment-gateway module, and keep the handlers thin (playbook T-06).

### [HIGH] Data access outside the model layer (AP-07)
File: src/AppManager.js:37, 40, 50, 54, 57, 69, 83, 92, 104, 106, 133
Description: db.get/db.run/db.all calls with SQL are made directly inside the route handlers.
Impact: Any schema change ripples into the HTTP code, and there is no single place for the queries.
Recommendation: Create model modules per table and call them from services (playbook T-05, T-06).

### [HIGH] Global mutable state (AP-08)
File: src/utils.js:9-15, 25
Description: The module-level `globalCache` object is mutated by logAndCache on every checkout (key `last_checkout_<userId>`) and exported, and `totalRevenue` is a module-level `let` that is also exported.
Impact: State is shared by every request with no bound, so memory grows with each new user. The coupling is hidden.
Recommendation: Remove the write-only cache and the unused counter, or inject any state that is really needed (playbook T-07).

### [HIGH] Tight coupling and no dependency injection (AP-09)
File: src/AppManager.js:2, 7, 45-46
Description: The constructor creates `new sqlite3.Database(':memory:')`. Config and helpers are required statically, and the payment "gateway" is inlined in the handler.
Impact: A test cannot swap in a fake DB or payment gateway, and changing the gateway means editing the checkout code.
Recommendation: Create the connection in a database module, inject it into models, and put the gateway behind its own module that the service receives (playbook T-07).

### [HIGH] Non-atomic multi-step writes and missing referential integrity (AP-10)
File: src/AppManager.js:50-57, 66-72, 133-135, 12-16
Description: The checkout writes user, enrollment, payment and audit log in separate statements with no transaction, and returns after partial writes (51, 55). A new user is inserted (69) before the payment can be denied (48). DELETE removes the user row but leaves its enrollments and payments behind (the response at line 135 admits it). The schema declares no foreign keys.
Impact: A failed payment insert leaves an enrollment with no payment. Denied checkouts still create accounts. Deleting a user leaves orphan enrollments and payments that the report shows as 'Unknown'.
Recommendation: Wrap checkout and delete in transactions, check the payment before any write, delete child rows (or cascade), and declare and enforce foreign keys (playbook T-08).

### [HIGH] Callback hell / deeply nested asynchronous flow (AP-11)
File: src/AppManager.js:37-77, 83-128, 57, 92, 104, 106, 133
Description: Checkout nests 6 levels of DB callbacks. The report tracks completion with manual counters (86, 93, 117-121). The `err` argument is ignored at 57, 92, 104, 106 and 133; at 92 an error leaves `enrollments` undefined and `.length` throws.
Impact: Code that is hard to read and extend, with a risk of sending no response or two. A DB error inside a callback throws an uncaught exception and kills the process.
Recommendation: Promisify the driver and rewrite the flows with async/await and a single error path (playbook T-09).

### [HIGH] Insecure runtime configuration (AP-12)
File: src/app.js:5-6, 12, package.json:7
Description: There is no error middleware and NODE_ENV is never set by the run command, so Express's default handler replies to malformed JSON with an HTML page that contains the stack trace. app.listen binds every interface.
Impact: Information disclosure: internal paths and module versions go to any client.
Recommendation: Add a centralized JSON error handler that never returns stacks, and make the host configurable from the environment (playbook T-01, T-12).

### [HIGH] Missing or weak input validation (AP-15)
File: src/AppManager.js:29-35, 46, 68, 132
Description: The checkout only checks that fields are present. `card` is used with `.startsWith` (46) and `pwd` with `Buffer.from` (utils.js:20) without type checks, and neither email format nor length is checked. `:id` on DELETE is not validated. Severity raised from MEDIUM because one anonymous request can crash the server.
Impact: `"card": 4111` (a number) throws a TypeError inside a sqlite callback, which is uncaught and stops the whole server (DoS). Objects or arrays sent as fields produce DB errors or get stored as-is.
Recommendation: Validate types, formats and lengths in the controller and answer 400 with the error envelope (playbook T-12).

### [MEDIUM] N+1 queries (AP-13)
File: src/AppManager.js:89-106
Description: The report runs one query per course (92), then one users query (104) and one payments query (106) per enrollment.
Impact: The number of queries grows as 1 + C + 2E, so latency rises with the data.
Recommendation: Use one JOIN query (courses LEFT JOIN enrollments/users/payments) and group in the service (playbook T-10).

### [MEDIUM] Duplicated code (AP-14)
File: src/AppManager.js:95-99, 118-122
Description: The "push course, decrement counter, respond at zero" completion block is copied in two places.
Impact: The copies can drift apart, and a fix to one leaves the other broken (double or missing response).
Recommendation: Extract it once; removing the counters with T-09/T-10 eliminates it (playbook T-11).

### [MEDIUM] Fragmented or unsafe error handling (AP-16)
File: src/AppManager.js:38, 41, 51, 55, 70, 84, 57, 92, 104, 106, 133, src/app.js:5-10
Description: Each callback handles errors by hand with a different text. A DB error on the course lookup is reported as 404 (38). Errors are ignored at 57, 92, 104, 106 and 133. There is no global error handler.
Impact: Hidden failures (DELETE reports success even when the DB fails), wrong status codes, process crashes on unexpected errors.
Recommendation: Add an async wrapper plus one error middleware with typed errors (playbook T-12).

### [MEDIUM] Inconsistent response contract (AP-18)
File: src/AppManager.js:35, 38, 41, 48, 51, 55, 70, 84, 135, 60, 87, 98, 121
Description: Errors are plain text ("Bad Request", "Curso não encontrado", ...) while successes are JSON. DELETE answers 200 with a text body even when the id does not exist or the DB failed.
Impact: Clients need parsing per route and per status, and failures are reported as success.
Recommendation: Use one JSON error envelope for every error, the correct statuses, and 404 for an unknown user (playbook T-12).

### [LOW] Magic numbers and magic strings (AP-19)
File: src/AppManager.js:21, 37, 46, 48, 68, 108, src/utils.js:19-22
Description: Literals with business meaning: card prefix "4", statuses 'PAID'/'DENIED', `active = 1`, default password "123456", the hash parameters 10000/2/10.
Impact: The meaning is hidden, and the status strings must be kept in sync by hand.
Recommendation: Move them to named constants (playbook T-14).

### [LOW] Poor naming (AP-20)
File: src/AppManager.js:4, 26, 29-33, 89, 102, src/utils.js:17
Description: Cryptic names u, e, p, cid, cc, c, enr and `self = this`. Vague module names `AppManager`/`utils`. `badCrypto`. Portuguese and English are mixed.
Impact: Slower to read, and the intent is hidden.
Recommendation: Use descriptive names, keeping the public field names usr/eml/pwd/c_id/card only at the HTTP boundary (playbook T-14).

### [LOW] Print-style logging (AP-21)
File: src/AppManager.js:45, src/utils.js:13, src/app.js:13
Description: console.log is used for operational messages, including card numbers and the gateway key.
Impact: No log levels, and sensitive data leaks into the logs.
Recommendation: Use a small leveled logger and never log sensitive fields (playbook T-14).

### [LOW] Dead code and unused imports (AP-22)
File: src/AppManager.js:2, src/utils.js:2-3, 5, 9-10, 12-15, 25
Description: `totalRevenue` is imported but never used, `globalCache` is exported but never imported, config.dbUser/dbPass/smtpUser are never read, and logAndCache writes a cache that nothing reads.
Impact: Noise, a false sense of features, and secrets kept around for nothing.
Recommendation: Delete them (playbook T-14).

================================
Total: 20 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
