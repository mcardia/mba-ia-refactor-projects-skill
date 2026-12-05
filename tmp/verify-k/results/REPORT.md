**Verification of run "k" (working tree) against the assignment**

## Would make a grader reject

1. **The solution README is stale.** `./README-refactor-arch.md` (Resultados) still describes runs `p1g`/`p2g`/`p3i` with 20/18/16 findings. This run produced 20/20/18 findings and 19/20/17 resolved, so `reports/` and the README now disagree.
2. **Most originally public routes now need credentials** (part 3): 12 of 19, 2 of 3 and 14 of 22. All respond correctly with README credentials, and every difference is listed under "Behavior changes". This is a human call on "endpoints continue to respond".
3. **One project leak in the skill**: `references/report-template.md` line 59 uses the example `models.py:28, 48-49, 58-60`, which is project 1's real file and SQL-injection lines.
4. **Seed passwords remain as literals** in all three projects, but only project 1 reports this as remaining (AP-03). Project 2 claims 20 of 20 resolved.
5. Nothing is committed yet (expected, per the brief).

## Part 1 — criteria and checklist

| | P1 | P2 | P3 |
|---|---|---|---|
| Stack / framework / domain | MET (Python, Flask 3.1.1, store API) | MET (Node, Express ^4.18.2, LMS checkout) | MET (Python, Flask 3.0.0, task manager) |
| Files analysed vs reality | 4 / 4, ~780 LOC | 3 / 3, 180 LOC | 15 / 15, 1,158 LOC |
| Routes inventoried vs reality | 19 / 19 | 3 / 3 | 22 / 22 |
| Findings (C/H/M/L) | 20 (5/6/5/4) | 20 (4/8/4/4) | 18 (3/5/6/4) |
| Line refs spot-checked, all correct | 20 | 18 | 25 |
| Ordered CRITICAL to LOW, then by AP id | MET | MET | MET |
| Deprecated APIs | N/A (none in baseline) | N/A (none in baseline) | MET (AP-17) |
| Stops and asks; no Write/Edit in phase12 | MET | MET | MET |
| MVC dirs, models, routes, controllers, central error handler, entry point | MET | MET | MET |

Items not fully met:
- **Template, P3:** several fields are bulleted multi-line blocks; AP-17 has an empty `File:` line followed by bullets. The template prescribes single-line fields.
- **Template, P1/P2:** a closing code fence follows the confirmation question (inherent to the template). P3 ends exactly on the question.
- **"No hardcoded" config:** app secrets are gone in all three, but seed passwords remain:
  - P1: `config/settings.py:28` (`admin123` default), `database/connection.py:62-63`
  - P2: `src/database/schema.js:33`
  - P3: `seed.py:12-14`

The reports in `./reports/` are byte-identical to the transcript output.

## Part 2 — clean boot (fresh venv / `npm install`, README steps only)

| | Boots | Errors / warnings | Imports declared | README |
|---|---|---|---|---|
| P1 (5411) | yes | none (Werkzeug dev-server notice only) | flask, flask_cors, werkzeug, itsdangerous: all declared | sufficient |
| P2 (5412) | yes | none | express, sqlite3: all declared | sufficient |
| P3 (5413) | yes, after `seed.py` | none; seed shows one `ResourceWarning` only with `PYTHONWARNINGS=default` | all 6 declared | sufficient |

- All three READMEs say the app does not load `.env` and show `export`; I confirmed variables reach the process that way.
- P1 needs `ADMIN_SQL_ENABLED=1` for `/admin/query` and P2 needs `ADMIN_TOKEN`; both are documented.
- All processes I started were stopped by PID and the ports are free again.

## Part 3 — endpoints

| | Anonymous replay (requests / identical / diffs) | Routes OK anonymously | Routes OK with credentials | Regressions | Unlisted |
|---|---|---|---|---|---|
| P1 | 28 / 10 / 18 | 6 of 19 (plus `/health` 200 minus 3 keys) | 19 of 19 status; 18 of 19 keys | 0 | 0 |
| P2 | 10 / 4 / 6 | 1 of 3 | 3 of 3 | 0 | 0 |
| P3 | 30 / 10 / 20 | 7 of 22 (8 by status with a password of 8+ chars) | 22 of 22 status; 19 of 22 keys | 0 | 0 |

Every difference is listed in that project's "Behavior changes":
- **P1:** 17 are 401 guards; `/health` drops `secret_key`, `debug`, `db_path`. With an admin token, errors gain `sucesso`, and `/admin/query` is 403 unless the flag is set.
- **P2:** 3 text errors became JSON; 2 are 401 guards; checkout with an existing e-mail is 401 without `pwd`. With the token, deleting an unknown id is 404 (was 200).
- **P3:** 16 are 401 guards; two former 500s are now 400; `password` is removed from 3 user responses; `POST /users` with the spec's 4-character password is 400 (minimum raised to 8).

Routes that were public and now require a login or token:
- **P1 (12):** `POST/PUT/DELETE /produtos`, `GET /usuarios`, `GET /usuarios/<id>`, `POST /pedidos`, `GET /pedidos`, `GET /pedidos/usuario/<id>`, `PUT /pedidos/<id>/status`, `GET /relatorios/vendas`, `POST /admin/query`, `POST /admin/reset-db`.
- **P2 (2):** `GET /api/admin/financial-report`, `DELETE /api/users/:id`. Checkout for an existing e-mail also needs that account's password.
- **P3 (14):** `GET /tasks`, `GET /tasks/<id>`, `GET /tasks/search`, `PUT/DELETE /tasks/<id>`, `GET /users`, `GET/PUT/DELETE /users/<id>`, `GET /users/<id>/tasks`, `GET /reports/summary`, `GET /reports/user/<id>`, `PUT/DELETE /categories/<id>`. `POST /users` with a role other than `user` needs admin.

Oddity in P3: reading tasks needs a session, while `POST /tasks` and `POST /categories` stay anonymous.

## Part 4 — skill content

- `diff -r` shows the three skill copies are identical.
- The catalog has 22 anti-patterns (5 CRITICAL, 7 HIGH, 6 MEDIUM, 4 LOW), with AP-17 as the deprecated-API table.
- The playbook has 14 transformations, each with before/after code.
- A token and literal cross-check against the baselines found no project identifier, route, message or business number, apart from the line-59 leak above. Examples use a neutral library domain.

Generic rules that read as written for one project:
- **P2:** "a default password used when the client sends none"; "an encoding used as if it were a hash"; "a counter decremented in each callback"; "abbreviated request field names"; "a cache written and never read"; the `Manager` class signals.
- **P3:** "tokens built by concatenating a constant with an id"; "a service class that no module imports"; "client-controlled `role` field accepted on update".
- **P1:** the client-supplied-SQL endpoint kept behind an opt-in flag (T-04); "an effect the code announces but never performs" (guidelines 5.9); "success flags present in some routes only".

Internal contradictions:
- AP-20 flags `utils`/`helpers` as poor names, while the guidelines and analysis file prescribe a `utils/` layer.
- T-04 says to report missing auth as "residual risk"; SKILL.md rule 7 and section 3.5 say residual risk is not a resolution.
- The T-12 Node "after" example uses `console.error`, which AP-21, T-14 and guidelines section 7 forbid.
- "Nothing after" the confirmation line conflicts with the template's closing fence.
- The execution order runs T-02/T-03 "inside the model layer" before T-05 creates it.

## Part 5 — run statistics (CLI 2.1.332, model `claude-opus-5-5`)

| Run | Turns | Seconds | USD |
|---|---|---|---|
| P1 phase 1-2 | 17 | 119.0 | 0.707 |
| P1 phase 3 | 113 | 734.4 | 5.318 |
| P2 phase 1-2 | 19 | 111.3 | 0.576 |
| P2 phase 3 | 93 | 530.8 | 3.749 |
| P3 phase 1-2 | 28 | 174.1 | 0.972 |
| P3 phase 3 | 128 | 939.5 | 6.640 |
| **Total** | **398** | **2,609.1** | **17.963** |

All six ended with `subtype=success`; each phase 3 continued its phase 1-2 session id.

My scripts, logs and replay outputs are in `/private<claude-tmp>/60100327-ee57-4284-8485-e08d189fe600/scratchpad/kb`.
