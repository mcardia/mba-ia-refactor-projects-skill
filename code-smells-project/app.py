"""Entry point (composition root): python app.py"""
import logging

from flask import Flask
from flask_cors import CORS

from config.settings import Settings
from database.connection import init_db
from middlewares.error_handler import register_error_handlers
from views.routes import BoundedIntConverter, views

logger = logging.getLogger(__name__)


def create_app(settings=Settings):
    app = Flask(__name__)
    app.config.from_object(settings)
    app.url_map.converters["int"] = BoundedIntConverter
    if app.config["CORS_ORIGINS"]:
        CORS(app, origins=app.config["CORS_ORIGINS"])
    init_db(app)
    register_error_handlers(app)
    app.register_blueprint(views)
    return app


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    application = create_app()
    logger.info("Servidor iniciado em http://%s:%s", Settings.HOST, Settings.PORT)
    application.run(host=Settings.HOST, port=Settings.PORT, debug=Settings.DEBUG)
