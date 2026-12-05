"""Sales report: aggregates from the order model plus the discount-tier rule."""
from config.constants import FAIXAS_DESCONTO
from models import pedido as pedido_model


def desconto_aplicavel(faturamento):
    for minimo, taxa in FAIXAS_DESCONTO:
        if faturamento > minimo:
            return faturamento * taxa
    return 0


def relatorio_vendas(conn):
    dados = pedido_model.estatisticas_vendas(conn)
    faturamento = dados["faturamento"]
    total_pedidos = dados["total_pedidos"]
    desconto = desconto_aplicavel(faturamento)
    return {
        "total_pedidos": total_pedidos,
        "faturamento_bruto": round(faturamento, 2),
        "desconto_aplicavel": round(desconto, 2),
        "faturamento_liquido": round(faturamento - desconto, 2),
        "pedidos_pendentes": dados["pendentes"],
        "pedidos_aprovados": dados["aprovados"],
        "pedidos_cancelados": dados["cancelados"],
        "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
    }
