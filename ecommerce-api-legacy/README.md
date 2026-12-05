# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express, refatorada para MVC.

## Como rodar

```bash
npm install
export ADMIN_TOKEN="um-token-longo-e-aleatorio"   # necessário para as rotas administrativas
npm start
```

A aplicação sobe em `http://127.0.0.1:3000`. O banco SQLite é em memória por padrão e carrega os
seeds no boot (usuário `leonan@fullcycle.com.br`, senha `123`).

A aplicação **não** lê arquivo `.env`; exporte as variáveis no shell (veja `.env.example`):

| Variável | Padrão | Uso |
|---|---|---|
| `HOST` | `127.0.0.1` | Interface de escuta (`0.0.0.0` para expor na rede) |
| `PORT` | `3000` | Porta HTTP |
| `DATABASE_PATH` | `:memory:` | Caminho do arquivo SQLite |
| `PAYMENT_GATEWAY_KEY` | vazio | Chave do gateway de pagamento (simulado) |
| `ADMIN_TOKEN` | vazio | Token exigido no header `X-Admin-Token`; vazio desabilita as rotas admin (403) |
| `LOG_LEVEL` | `info` | `error`, `warn` ou `info` |

## Rotas

| Método | Caminho | Acesso |
|---|---|---|
| POST | `/api/checkout` | público; e-mail já cadastrado exige a senha (`pwd`) da conta |
| GET | `/api/admin/financial-report` | header `X-Admin-Token` |
| DELETE | `/api/users/:id` | header `X-Admin-Token`; remove também matrículas e pagamentos do usuário |

Erros respondem sempre JSON no formato `{ "error": "<mensagem>" }`.

## Estrutura

```
src/
├── app.js            # composição: config, banco, camadas, servidor
├── config/           # variáveis de ambiente e constantes de negócio
├── database/         # conexão sqlite (promises, transações), schema e seed
├── models/           # acesso a dados por tabela
├── services/         # checkout, relatório financeiro, gateway de pagamento
├── controllers/      # leitura/validação da requisição e resposta HTTP
├── routes/           # express.Router por recurso
├── middlewares/      # async wrapper, guarda admin, tratamento de erros
└── utils/            # erros, logger, hash de senha
```

Exemplos de requisições estão em `api.http`.
