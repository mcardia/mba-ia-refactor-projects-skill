# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`, organizada em camadas MVC.

## Como rodar

```bash
pip install -r requirements.txt
python seed.py
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000`. O `seed.py` popula o banco SQLite (`instance/tasks.db`) com usuários, categorias e tasks de exemplo. **Rode-o antes do primeiro boot**, senão os endpoints retornam listas vazias. Ele apaga e recria os dados.

## Configuração (variáveis de ambiente)

A aplicação lê variáveis de ambiente reais e **não** carrega arquivo `.env`. O `.env.example` só lista as variáveis com valores de referência. Exporte-as antes de iniciar, por exemplo:

```bash
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
export APP_PORT=5050
python app.py
```

| Variável | Padrão | Uso |
|---|---|---|
| `SECRET_KEY` | aleatória a cada boot | assina os tokens de login (sem ela, os tokens deixam de valer quando o servidor reinicia) |
| `DATABASE_URL` | `sqlite:///tasks.db` | URI do SQLAlchemy (caminho SQLite relativo fica em `instance/`) |
| `APP_HOST` / `APP_PORT` | `127.0.0.1` / `5000` | endereço do servidor |
| `APP_DEBUG` | `0` | `1` liga o modo debug (só em desenvolvimento) |
| `CORS_ORIGINS` | vazio (sem CORS) | origens permitidas, separadas por vírgula |
| `TOKEN_MAX_AGE_SECONDS` | `28800` | validade do token |

## Autenticação

`POST /login` devolve um `token` assinado. Envie-o como `Authorization: Bearer <token>`. O token deixa de valer quando expira, quando a senha da conta muda ou quando a conta é desativada ou removida. Usuários do seed: `joao@email.com` / `1234` (admin), `maria@email.com` / `abcd` (user) e `pedro@email.com` / `pass` (manager).

| Acesso | Rotas |
|---|---|
| Público | `GET /`, `GET /health`, `POST /login`, `POST /users` (role `user`), `POST /tasks`, `GET /tasks/stats`, `GET /categories`, `POST /categories` |
| Sessão válida | `GET /tasks`, `GET /tasks/<id>`, `GET /tasks/search`, `PUT /tasks/<id>`, `PUT /categories/<id>` |
| A própria conta ou admin | `GET/PUT /users/<id>`, `GET /users/<id>/tasks`, `GET /reports/user/<id>` (alterar `role`/`active` exige admin) |
| Admin | `GET /users`, `DELETE /users/<id>`, `DELETE /tasks/<id>`, `DELETE /categories/<id>`, `GET /reports/summary`, `POST /users` com role diferente de `user` |

## Estrutura

```
app.py            # create_app() + run
config/           # settings (env) e constantes de negócio
database.py       # extensão SQLAlchemy, foreign keys do SQLite, commit transacional
models/           # entidades + consultas
services/         # relatórios e agregações
controllers/      # casos de uso + validação de entrada
routes/           # blueprints (views) + serializers
middlewares/      # autenticação e tratamento centralizado de erros
utils/            # erros de domínio e utc_now()
seed.py           # dados iniciais
```
