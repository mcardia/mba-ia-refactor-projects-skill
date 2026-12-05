"""Business constants shared by every layer."""

API_VERSION = "1.0.0"

CATEGORIAS_VALIDAS = ["informatica", "moveis", "vestuario", "geral", "eletronicos", "livros"]
CATEGORIA_PADRAO = "geral"

STATUS_PENDENTE = "pendente"
STATUS_APROVADO = "aprovado"
STATUS_ENVIADO = "enviado"
STATUS_ENTREGUE = "entregue"
STATUS_CANCELADO = "cancelado"
STATUS_PEDIDO_VALIDOS = [STATUS_PENDENTE, STATUS_APROVADO, STATUS_ENVIADO, STATUS_ENTREGUE,
                         STATUS_CANCELADO]

TIPO_ADMIN = "admin"
TIPO_CLIENTE = "cliente"

# Sales report discount tiers: (minimum revenue, exclusive) -> rate, checked from the highest.
FAIXAS_DESCONTO = [(10000, 0.10), (5000, 0.05), (1000, 0.02)]

NOME_PRODUTO_MIN = 2
NOME_PRODUTO_MAX = 200
DESCRICAO_MAX = 2000
NOME_USUARIO_MAX = 200
EMAIL_MAX = 254
SENHA_MAX = 200
SQL_MAX = 5000

PRECO_MAX = 1_000_000_000
ESTOQUE_MAX = 1_000_000_000
QUANTIDADE_MAX = 1_000_000
ITENS_POR_PEDIDO_MAX = 100
SQLITE_INT_MAX = 2**63 - 1
