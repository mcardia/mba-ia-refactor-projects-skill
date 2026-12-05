"""Entry point (composition root): build the app from settings, wire layers, start the server."""
import logging

from flask import Flask
from flask_cors import CORS

import models  # noqa: F401  (registers the ORM models before create_all)
from config.settings import Settings
from database import db
from middlewares.error_handler import register_error_handlers
from routes import register_routes


def create_app(settings=Settings):
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = settings.DATABASE_URL
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = settings.SECRET_KEY
    app.config['TOKEN_MAX_AGE_SECONDS'] = settings.TOKEN_MAX_AGE_SECONDS

    if settings.CORS_ORIGINS:
        CORS(app, origins=settings.CORS_ORIGINS)
    db.init_app(app)
    register_error_handlers(app)
    register_routes(app)

    with app.app_context():
        db.create_all()
    return app


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s')
    create_app().run(debug=Settings.DEBUG, host=Settings.HOST, port=Settings.PORT)
