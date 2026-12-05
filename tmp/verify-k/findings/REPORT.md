## 1. Verdict per project

- **P1 code-smells-project:** 20 findings, 17 eliminated, 0 untouched, 3 partial (1 declared). The "19 of 20, remaining AP-03" count is essentially accurate; two minor residues are undeclared.
- **P2 ecommerce-api-legacy:** 20 findings, 17 eliminated, 0 untouched, 3 partial. "20 of 20, Remaining: None" is not accurate: the seed-password literal that P1 declares as Remaining appears here only as a closing Note.
- **P3 task-manager-api:** 18 findings, 14 eliminated, 0 untouched, 4 partial. "17 of 18" understates: AP-03 and AP-14 residues are undeclared, and the AP-04 Remaining text omits the read exposure.

No professor-class break (anonymous to admin) was reproduced in any project.

## 2. Findings not fully eliminated

| Proj | Finding | Request / file:line | Observed | Evidence | Declared |
|---|---|---|---|---|---|
| P3 | AP-04 unprotected endpoints (write) | `POST /users` → `POST /login` → `PUT /tasks/1 {"title":"hacked"}`, `PUT /categories/1`; anonymous `POST /tasks {"user_id":1}`, `POST /categories` | 200/201; a self-registered account overwrites every task and category that the admin-only DELETE protects | REPRODUCED | DECLARED |
| P3 | AP-04 (read) | same self-registered token: `GET /tasks`, `GET /tasks/search?user_id=1`; anonymous `GET /tasks/stats`, `GET /categories` | 200; `/users/1/tasks` answers 403 but `/tasks/search?user_id=1` returns the same tasks; `/tasks` leaks every user's id and name while `GET /users` is admin-only | REPRODUCED | UNDECLARED (only in the access table; Remaining says reads are blocked) |
| P3 | AP-03 credential storage | `seed.py:13-15`, README; `POST /login {"email":"joao@email.com","password":"1234"}` | The seed literals the finding names are unchanged and below the app's own 8-char minimum; the login returns an admin token | REPRODUCED | UNDECLARED (Behavior changes only) |
| P3 | AP-14 duplicated code | `routes/serializers.py:23-34` (`user_task_list`) | The hand-written task mapping the finding names (omitting `tags`/`user_id`) still sits next to `Task.to_dict()` | READ-ONLY | UNDECLARED |
| P3 | AP-15 input validation | `POST /users {"email":"a@b\n",...}` | 201; email stored with trailing newline (`re.match` + `$`) | REPRODUCED | UNDECLARED (minor) |
| P2 | AP-03/AP-01 credentials | `src/database/schema.js:31`, README, `api.http`; checkout with `eml=leonan@fullcycle.com.br`, `pwd=123` | 200; anyone who reads the repo can attach enrollments to the seed account (the AP-04 impact for that account) | REPRODUCED | UNDECLARED (Note, counted resolved) |
| P2 | AP-18 response contract | `DELETE /api/users/23` with valid token | 200 `text/html` plain-text body; every other response is JSON | REPRODUCED | UNDECLARED (minor) |
| P2 | AP-15 input validation | checkout with `eml:"nu\u0000l@z.co"` or `usr:"Z\u0000Q"` | 200; NUL characters stored | REPRODUCED | UNDECLARED (minor) |
| P1 | AP-03 credential storage | `config/settings.py:28`, `database/connection.py:63-66` | `admin123` default plus the two client seed passwords are literals | REPRODUCED | DECLARED |
| P1 | AP-15/16 5xx on input | admin + `ADMIN_SQL_ENABLED=1`: `POST /admin/query {"sql":"SELECT x'00ff' AS b"}` | 500 with a traceback in the log (bytes not JSON-serializable); the summary claims zero 5xx | REPRODUCED | UNDECLARED (minor) |
| P1 | AP-21 print-style logging | `services/notification_service.py:10-18` | Email/SMS/push and "preparar envio" are still only log lines; the Impact clause "notifications are not real" holds, moved to the service layer | READ-ONLY | UNDECLARED (minor) |

One adjacent defect outside any Impact line: P2 reuses a deleted user's id (deleted user 23, next signup got 23), so that account inherits the old `audit_logs` lines "… por 23".

## 3. Previously found problems

- **NaN / Infinity / 1e400 / integers beyond 64 bits:** fixed in P1, P2 and P3 (body, query and path); no 5xx and no bad rows in the databases.
- **Announced-but-never-performed effect:** P1 cancel now returns stock (26 → 30, a second cancel does not double it); the notification simulation persists in the service layer (table). P3's `NotificationService` was removed.
- **HTML for unknown routes or wrong methods:** fixed in all three (JSON 404/405).
- **Delete of a missing record answering success:** fixed in all three (404); P1 status update of a missing order is also 404.
- **Token surviving deletion or inherited via id reuse:** fixed in P1 (tokens are 401 after reset-db) and P3 (deleted user's token is 401; the new account reusing id 4 does not inherit it; tokens die on password change and while disabled). P2 has no sessions.
- **Protected on listing but readable per id:** fixed in P1. Not fixed in P3 in variant form (`/tasks/search?user_id=`, `/tasks`).
- **Anonymous updates overwriting what a guarded delete protects:** fixed in P1 (`PUT /produtos` is admin-only). In P3 it now needs a session, but self-registration provides one (declared). Not applicable to P2.

## 4. Security findings attacked and not broken

- **P1 AP-02:** login and search SQL injection return 401 or empty results.
- **P1 AP-04:** all 12 guarded routes hold against anonymous, client and self-registered callers (including `tipo:"admin"` and a duplicate admin email), empty or forged tokens (old literal key), and another user's `usuario_id`.
- **P1 AP-03 exposure:** no `senha` in any response; `/admin/query` returns it as NULL even through WHERE and subqueries, and refuses writes, multi-statements, PRAGMA and ATTACH; no email or hash in logs.
- **P1 AP-10:** 30 concurrent orders on stock 40 gave 20 created, 10 rejected, stock 0; a referenced product cannot be deleted (409). `SEED_ADMIN_PASSWORD` set makes `admin123` fail.
- **P2 AP-04:** token unset gives 403; set gives 401 for missing, empty, prefix, wrong-header, query-string and case-variant paths; an existing email needs its password.
- **P2 AP-03:** no "123456" default; salted scrypt; only `****1111` in logs, no key.
- **P2 AP-10:** a denied card creates no user; delete cascades with zero orphans; 8 racing signups gave one 200 and seven 409.
- **P2 AP-15/12:** `card: 4111` returns 400, no crash, no stack traces.
- **P3 AP-04 takeover/escalation:** anonymous, self-registered and manager callers cannot PUT another account, change `role`/`active`, register admin or manager, delete anything, or read `/users` and the reports; the old `fake-jwt-token-1` is rejected.
- **P3 AP-03:** no password in responses; a legacy MD5 row is upgraded on login and the hash itself is not accepted as a password.
- **P3 AP-10:** foreign keys enforced; category delete detaches tasks; no orphans.

## 5. Regressions and changes beyond the audit

Differential runs against the baseline copies (P1 148 requests, P2 50, P3 201) found no unlisted change of substance. Unlisted but minor:

- **P1:** new caps return 400 where the original succeeded: `preco` or `estoque` above 1e9, more than 100 items per order, `quantidade` above 1e6. Product names are now length-checked after trim (`" a "`). After `/admin/reset-db` no admin exists until restart.
- **P2:** `c_id` as `"01"`, `" 1"` or `"1.0"` now returns 400 although the summary says numeric strings keep working; whitespace-only `usr` or `pwd` returns 400.
- **P3:** `GET /tasks/search?priority=%2B1` returns 400.
- **P1 and P3:** a JSON body with a UTF-8 BOM returns 400. P2 still accepts it.

Listed changes that go beyond what the finding required: P3 rejects numeric-string `user_id`/`category_id`, and P1 answers 409 when a cancelled order changes status.

Scripts and logs are in `/private<claude-tmp>/60100327-ee57-4284-8485-e08d189fe600/scratchpad/ka`. Nothing was written inside the repository, and every process I started was stopped.
