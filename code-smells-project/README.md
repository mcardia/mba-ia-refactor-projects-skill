# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000`. O banco SQLite (`loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo (senhas guardadas com hash).

## Configuração (variáveis de ambiente)

O app não lê arquivo `.env`; exporte as variáveis antes de rodar (`.env.example` lista os nomes):

```bash
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
export APP_PORT=5000
python app.py
```

| Variável | Padrão | Uso |
|---|---|---|
| `SECRET_KEY` | aleatória a cada boot | assina os tokens de login (sem ela, tokens expiram a cada reinício) |
| `APP_DEBUG` | `0` | `1` liga o modo debug do Flask (nunca em produção) |
| `APP_HOST` / `APP_PORT` | `127.0.0.1` / `5000` | endereço de escuta |
| `APP_ENV` | `producao` | valor informado em `/health` |
| `DATABASE_PATH` | `loja.db` | arquivo SQLite |
| `CORS_ORIGINS` | vazio (sem CORS) | origens permitidas, separadas por vírgula |
| `TOKEN_MAX_AGE_SECONDS` | `28800` | validade do token de login |
| `ADMIN_SQL_ENABLED` | `0` | `1` habilita `POST /admin/query` (somente leitura, só admin) |
| `SEED_ADMIN_PASSWORD` | `admin123` | senha do admin criado num banco **novo**; defina antes do primeiro boot em qualquer ambiente real |

## Autenticação

`POST /login` devolve `dados.token`. Envie `Authorization: Bearer <token>` nas rotas protegidas:

- **admin**: `POST/PUT/DELETE /produtos`, `GET /usuarios`, `GET /pedidos`, `PUT /pedidos/<id>/status`, `GET /relatorios/vendas`, `POST /admin/reset-db`, `POST /admin/query`
- **próprio usuário ou admin**: `GET /usuarios/<id>`, `GET /pedidos/usuario/<id>`, `POST /pedidos` (`usuario_id` deve ser o do token)
- **públicas**: `GET /`, `GET /health`, `GET /produtos`, `GET /produtos/busca`, `GET /produtos/<id>`, `POST /usuarios`, `POST /login`

Usuário admin de exemplo: `admin@loja.com` / `admin123`.

## Estrutura

```
app.py                  entry point (create_app + run)
config/                 settings (ambiente) e constantes de negócio
database/connection.py  conexão por requisição, transações, schema e seed
models/                 acesso a dados (SQL parametrizado)
services/               pedidos, relatório de vendas, notificações
controllers/            fluxo de cada endpoint + validação
views/routes.py         rotas (Blueprint) e nível de acesso
middlewares/            autenticação e tratamento central de erros
utils/errors.py         exceções de domínio
```
