"""Customer and operations notifications. There is no real gateway yet: each notification is
logged (ids only, no personal data) so a provider can be plugged in here."""
import logging

logger = logging.getLogger(__name__)


def pedido_criado(pedido_id, usuario_id):
    for canal in ("email", "sms", "push"):
        logger.info("Notificação %s: pedido %s criado para usuário %s", canal, pedido_id, usuario_id)


def pedido_aprovado(pedido_id):
    logger.info("Notificação: pedido %s aprovado, preparar envio", pedido_id)


def pedido_cancelado(pedido_id):
    logger.info("Notificação: pedido %s cancelado, estoque devolvido", pedido_id)
