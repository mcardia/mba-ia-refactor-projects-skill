"""URL + method -> controller mapping, with the access level of each route.

Open routes (no AP-04 impact possible): GET /, GET /health (counts only), product catalog reads,
POST /usuarios (always creates a 'cliente'), POST /login."""
from flask import Blueprint
from werkzeug.routing import IntegerConverter

from config.constants import SQLITE_INT_MAX
from controllers import (pedido_controller, produto_controller, relatorio_controller,
                         sistema_controller, usuario_controller)
from middlewares.auth import require_admin, require_self_or_admin, require_session


class BoundedIntConverter(IntegerConverter):
    """<int:...> limited to what SQLite can store; larger ids are a 404, not a driver error."""

    def __init__(self, url_map, **kwargs):
        kwargs.setdefault("max", SQLITE_INT_MAX)
        super().__init__(url_map, **kwargs)


views = Blueprint("views", __name__)


def rota(path, view, methods, guard=None):
    views.add_url_rule(path, view.__name__, guard(view) if guard else view, methods=methods)


rota("/", sistema_controller.index, ["GET"])
rota("/health", sistema_controller.health_check, ["GET"])

rota("/produtos", produto_controller.listar_produtos, ["GET"])
rota("/produtos/busca", produto_controller.buscar_produtos, ["GET"])
rota("/produtos/<int:produto_id>", produto_controller.buscar_produto, ["GET"])
rota("/produtos", produto_controller.criar_produto, ["POST"], require_admin)
rota("/produtos/<int:produto_id>", produto_controller.atualizar_produto, ["PUT"], require_admin)
rota("/produtos/<int:produto_id>", produto_controller.deletar_produto, ["DELETE"], require_admin)

rota("/usuarios", usuario_controller.listar_usuarios, ["GET"], require_admin)
rota("/usuarios/<int:usuario_id>", usuario_controller.buscar_usuario, ["GET"],
     require_self_or_admin("usuario_id"))
rota("/usuarios", usuario_controller.criar_usuario, ["POST"])
rota("/login", usuario_controller.login, ["POST"])

rota("/pedidos", pedido_controller.criar_pedido, ["POST"], require_session)
rota("/pedidos", pedido_controller.listar_todos_pedidos, ["GET"], require_admin)
rota("/pedidos/usuario/<int:usuario_id>", pedido_controller.listar_pedidos_usuario, ["GET"],
     require_self_or_admin("usuario_id"))
rota("/pedidos/<int:pedido_id>/status", pedido_controller.atualizar_status_pedido, ["PUT"],
     require_admin)

rota("/relatorios/vendas", relatorio_controller.relatorio_vendas, ["GET"], require_admin)

rota("/admin/reset-db", sistema_controller.reset_database, ["POST"], require_admin)
rota("/admin/query", sistema_controller.executar_query, ["POST"], require_admin)
