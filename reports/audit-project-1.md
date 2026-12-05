================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code

## Summary
CRITICAL: 5 | HIGH: 6 | MEDIUM: 5 | LOW: 4

## Findings

### [CRITICAL] Hardcoded credentials and secrets (AP-01)
File: app.py:7, controllers.py:289
Description: The Flask signing key is a literal, app.config["SECRET_KEY"] = "minha-chave-super-secreta-123", and the same literal is written again in the /health response.
Impact: Anyone who can read the repo, or anyone at all who calls GET /health, gets the signing key and can forge any token or session signed with it. Rotating the key means changing the code.
Recommendation: Read SECRET_KEY (and the DB path, debug flag, host and port) from environment variables in a config module, generate a random key when none is set, and never return it in a response (playbook T-01).

### [CRITICAL] SQL injection through dynamic query construction (AP-02)
File: models.py:28, 48-49, 58-60, 68, 92, 110, 127-128, 140, 149-150, 155, 158-160, 164-165, 174, 188, 192, 220, 224, 280, 291, 293, 295, 297
Description: Every query except the seed glues values into the SQL text, for example "SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'" and " AND (nome LIKE '%" + termo + "%' ...".
Impact: Sending senha = "' OR '1'='1" to POST /login logs in as the first user, who is the admin. Sending q = "' UNION SELECT ..." to GET /produtos/busca reads any table. Text fields in POST/PUT /produtos and POST /usuarios can rewrite or break the SQL statement.
Recommendation: Use bound parameters (?) for every value in every query (playbook T-02).

### [CRITICAL] Insecure credential storage and exposure (AP-03)
File: models.py:83, 99, 110, 127-128, database.py:76-78, controllers.py:161, 179, 182, 289
Description: Passwords are stored and compared as plaintext (INSERT ... senha, WHERE senha = '...'). The seed contains plaintext passwords such as "admin123". GET /usuarios and GET /usuarios/<id> return the "senha" field. User emails are printed to the log, and /health returns the secret key.
Impact: One anonymous GET /usuarios returns every account's password, the admin's included. A copy of the database or of the logs exposes every credential and email address.
Recommendation: Hash passwords with werkzeug.security (generate_password_hash / check_password_hash), migrate the plaintext rows already stored, remove "senha" from every serializer, and stop logging emails and secrets (playbook T-03).

### [CRITICAL] Unprotected privileged or destructive endpoints (AP-04)
File: app.py:47-57, app.py:59-78, app.py:14-16, app.py:18-19, app.py:23-26, app.py:28, controllers.py:167-183
Description: POST /admin/reset-db deletes all four tables and POST /admin/query runs any SQL the client sends, both with no authentication. The project has a login (POST /login) and a role column (usuarios.tipo = 'admin'/'cliente'), but login issues no token and no route ever checks a session or a role. POST/PUT/DELETE /produtos/<id>, GET /usuarios, GET /usuarios/<id>, GET /pedidos, GET /pedidos/usuario/<id>, PUT /pedidos/<id>/status and GET /relatorios/vendas are open to anyone, and POST /pedidos accepts any usuario_id in the body.
Impact: Any anonymous caller can wipe the database, run DROP TABLE or SELECT * FROM usuarios, change product prices, delete products, read every user and every order, change the status of any order, read the revenue report, and place orders in another user's name.
Recommendation: Make /login issue a signed, expiring token. Add a guard that validates the token, reloads the user (so a deleted account's token stops working) and checks the role. Admin role for: /admin/reset-db, /admin/query, POST/PUT/DELETE /produtos, GET /usuarios, GET /pedidos, PUT /pedidos/<id>/status, GET /relatorios/vendas. The user's own session or the admin role for: GET /usuarios/<id>, GET /pedidos/usuario/<id>, POST /pedidos (usuario_id must be the caller's own id unless the caller is admin). There is no route that updates a user account (playbook T-04).

### [CRITICAL] God class / God module (AP-05)
File: models.py:1-314, app.py:1-88
Description: models.py (314 lines) combines data access with business rules: the order workflow (stock check, total, stock decrement, lines 133-169) and the discount tiers of the sales report (lines 256-262). It also builds response-shaped dicts. app.py combines configuration, route registration, inline handlers with raw SQL (lines 47-78) and server startup.
Impact: No rule can be tested without a real database. Any change to the schema, a rule or a route edits the same files, and the order and report logic cannot be reused.
Recommendation: Split into config/, models/ (data access only), services/ (order and report rules, notifications), controllers/, routes/ (blueprints) and an error-handling module, with app.py as a thin entry point (playbook T-05, T-06, T-07).

### [HIGH] Business logic in the controller / route layer (AP-06)
File: controllers.py:43-54, controllers.py:205-210, controllers.py:242-250
Description: The handlers own the product validation rules and the category whitelist, run the post-order notifications (email/SMS/push printed at lines 208-210) and decide the side effects of a status change ("aprovado" -> prepare shipment, "cancelado" -> return stock, lines 247-250).
Impact: These rules can only run through an HTTP request and cannot be reused or unit-tested. The cancel transition promises to return stock and never does.
Recommendation: Move validation into validators, order and status workflows into an order service, and notifications into a notification service (playbook T-06).

### [HIGH] Data access outside the model layer (AP-07)
File: app.py:49-55, app.py:66-76, controllers.py:266-274
Description: The reset-db and query handlers in app.py, and health_check in controllers.py, call get_db() and cursor.execute directly.
Impact: Schema knowledge is spread across three files, so any schema change has to be traced through the entry point and the controllers.
Recommendation: Move these queries into model functions and call them from controllers (playbook T-05, T-06).

### [HIGH] Global mutable state (AP-08)
File: database.py:4, database.py:8-11
Description: The module-level db_connection = None is set lazily through `global db_connection`. All requests share one sqlite3 connection opened with check_same_thread=False.
Impact: Concurrent requests share one connection and its open transaction, so one request can commit or see another's partial writes. Results depend on request order, and tests cannot isolate state.
Recommendation: Open one connection per request (flask.g) through an app-factory init function, and close it in teardown_appcontext (playbook T-07).

### [HIGH] Tight coupling and no dependency injection (AP-09)
File: database.py:5, database.py:10, models.py:1, controllers.py:2-3
Description: The database path is a literal ("loja.db"), and the connection is created inside get_db by sqlite3.connect. Models and controllers import that concrete function and the models module directly.
Impact: The database cannot be swapped for a test or temporary database, and every layer depends on the concrete sqlite global.
Recommendation: Use create_app(config) to inject the DB path from configuration, and give models the request-scoped connection (playbook T-07).

### [HIGH] Non-atomic multi-step writes and missing referential integrity (AP-10)
File: models.py:139-168, models.py:65-70, app.py:51-55
Description: criar_pedido reads the stock (line 144), then inserts the order, the items and the stock updates as separate statements with one commit at the end and no rollback. If an item fails midway, the pending writes stay on the shared connection. deletar_produto deletes a product that order items still reference. reset-db runs four DELETEs with no rollback path.
Impact: Two concurrent orders can both pass the stock check and drive stock negative. A failure halfway leaves an order without items, or decremented stock, that a later commit on the same connection persists. Deleting a product leaves orphan items, shown as "Desconhecido".
Recommendation: Wrap each workflow in a transaction with rollback, decrement stock conditionally (UPDATE ... WHERE estoque >= ?), and block deleting a product that order items reference (playbook T-08).

### [HIGH] Insecure runtime configuration (AP-12)
File: app.py:8, app.py:9, app.py:88, controllers.py:286-289
Description: The app runs with DEBUG=True and app.run(host="0.0.0.0", debug=True). CORS(app) allows every origin. /health returns "debug": True, "db_path" and the secret key.
Impact: The Werkzeug interactive debugger is exposed on all interfaces, which allows remote code execution. Any website can call the API from a browser, and internal settings leak to anyone.
Recommendation: Read debug, host and the CORS origins from the environment (debug off and 127.0.0.1 by default), and strip internal settings from /health (playbook T-01, T-12).

### [MEDIUM] N+1 queries (AP-13)
File: models.py:187-199, models.py:219-231, models.py:139-141, models.py:155-156, models.py:239-254, controllers.py:268-274
Description: Order listings run one query per order and then one query per item to get the product name. criar_pedido looks up each product twice. The report runs five separate COUNT/SUM queries, and health runs four.
Impact: The number of queries grows with orders × items, and listing latency grows with the data.
Recommendation: Use one JOIN with grouping for the order listings, one IN lookup for the order's products, and conditional aggregation for the report counts (playbook T-10).

### [MEDIUM] Duplicated code (AP-14)
File: models.py:12-21, 31-40, 304-313, models.py:79-86, 95-102, models.py:171-201, 203-233, controllers.py:28-46, 72-90
Description: The product row-to-dict mapping appears three times and the user mapping twice. get_pedidos_usuario and get_todos_pedidos are identical except for the WHERE clause. The product validation chain is copied between create and update, and the update copy has already drifted: it lacks the name-length and category checks.
Impact: Every fix has to be applied in several places, and the copies already behave differently: PUT accepts a category or name that POST rejects.
Recommendation: Use one serializer per entity, one order-listing function with an optional filter, and one product validator shared by create and update (playbook T-11).

### [MEDIUM] Missing or weak input validation (AP-15)
File: controllers.py:26-28, 43-50, 81-90, 118-121, 153-158, 169-170, 195-201, 239-245, models.py:144, models.py:146
Description: Fields are only checked for presence. preco and estoque are compared with < without checking their type (a string raises TypeError -> 500). float(preco_min) is not guarded. login and atualizar_status_pedido call .get on a body that may be None. The email format and the name/description lengths are not checked. Order items are not checked: produto_id and quantidade can be missing, non-numeric or negative, and usuario_id and pedido_id are not checked for existence.
Impact: Bad input gives 500 errors. A quantidade of -5 increases stock and creates an order with a negative total. Orders can be created for users who do not exist, and the status of an order that does not exist "updates" with 200.
Recommendation: Add validators for type, range, length and existence on every body field, query parameter and path parameter, and return 400/404 in the project's envelope (playbook T-12).

### [MEDIUM] Fragmented or unsafe error handling (AP-16)
File: controllers.py:10-12, 21-22, 60-62, 95-96, 108-109, 125-126, 133-134, 143-144, 164-165, 185-186, 218-220, 226-227, 234-235, 254-255, 261-262, 291-292, app.py:77-78
Description: Every handler wraps its body in `except Exception as e` and returns jsonify({"erro": str(e)}), 500. There is no global errorhandler, so an unknown path or a wrong method returns Flask's HTML page.
Impact: Exception text (SQL errors, Python type errors) leaks to clients, and client mistakes such as a malformed JSON body come back as 500. Error formats differ between routes.
Recommendation: Add custom exceptions plus a single registered error handler (including 404/405/500) that returns the {"erro": ...} envelope with a generic message for unexpected errors, and remove the per-handler try/except (playbook T-12).

### [MEDIUM] Inconsistent response contract (AP-18)
File: controllers.py:20, 183, 206, controllers.py:29, 70, 142, controllers.py:292, controllers.py:245-252
Description: Some errors include "sucesso": False (lines 20, 183, 206) and most do not (for example 29, 70, 142). Health errors use {"status": "erro", "detalhes": ...}. Updating the status of an order that does not exist returns 200 "Status atualizado".
Impact: Clients need per-route error parsing, and a failed update looks like a success.
Recommendation: Use one error envelope built by the central handler, and return 404 for missing records (playbook T-12).

### [LOW] Magic numbers and magic strings (AP-19)
File: controllers.py:47-52, controllers.py:242, models.py:256-262, models.py:150, 247, 250, 253, app.py:35, controllers.py:285
Description: Name length limits 2/200, the category list, the status list, discount thresholds 10000/5000/1000 with rates 0.1/0.05/0.02, status literals 'pendente'/'aprovado'/'cancelado' and the version "1.0.0" are repeated as literals.
Impact: The meaning of each value is invisible, and changing a rule means hunting literals across files.
Recommendation: Move them to named constants in a constants module (playbook T-14).

### [LOW] Poor naming (AP-20)
File: controllers.py:14, 56, 64, 98, 136, 160, models.py:24, 43, 54, 65, 89, models.py:187, 191, 219, 223
Description: The builtin id is shadowed as a parameter and a local in many functions, and cursor2/cursor3 are numbered variants of the same name.
Impact: Readers lose track of the builtin, and the numbered cursors hide what each query is for.
Recommendation: Rename to produto_id/usuario_id and use descriptive query helpers (playbook T-14).

### [LOW] Print-style logging (AP-21)
File: controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219, 248, 250, app.py:56, 83-86
Description: Operational messages and the simulated email/SMS/push side effects are print() calls, and some of them include user emails.
Impact: Logs have no levels or structure, personal data leaks into stdout, and notifications are not real or replaceable.
Recommendation: Use the logging module with a module logger, put notifications behind a notification service, and keep personal data out of logs (playbook T-14).

### [LOW] Dead code and unused imports (AP-22)
File: models.py:2, database.py:2
Description: `import sqlite3` in models.py and `import os` in database.py are never referenced (searched every source file).
Impact: Noise, and they suggest dependencies that do not exist.
Recommendation: Remove them (playbook T-14).

================================
Total: 20 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
