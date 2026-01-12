"""Application factory and blueprint registration for the Flask API."""

from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from config import SECRET_KEY, JWT_SECRET_KEY, DEBUG
from models.db import init_db, close_db
from routes.auth_routes import auth_bp
from routes.book_routes import book_bp
from routes.order_routes import order_bp
from routes.manager_routes import manager_bp
from routes.cart_routes import cart_bp 
from routes.customer_routes import customer_bp

def create_app():
    """Initialize Flask, wire extensions, and register all blueprints."""
    app = Flask(__name__)
    app.config["SECRET_KEY"] = SECRET_KEY
    app.config["JWT_SECRET_KEY"] = JWT_SECRET_KEY

    CORS(app)  # allow cross-origin requests for the client
    JWTManager(app)  # enable JWT auth for protected routes

    # Attach blueprints for feature areas
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(book_bp, url_prefix="/books")
    app.register_blueprint(order_bp, url_prefix="/orders")
    app.register_blueprint(manager_bp, url_prefix="/manager")
    app.register_blueprint(cart_bp, url_prefix="/cart")
    app.register_blueprint(customer_bp, url_prefix="/customer")

    @app.teardown_appcontext
    def teardown_db(exception):
        """Close any open DB connection after each request/app context."""
        close_db()

    return app

if __name__ == "__main__":
    app = create_app()
    app.run(debug=DEBUG)  # local development entrypoint
