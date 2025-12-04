from .admin_routes import admin_bp
from .user_routes import user_bp
from .auth_routes import auth_bp
from .api_routes import api_bp
from .chatbot_routes import chatbot_bp

def init_routes(app):
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(api_bp, url_prefix='/api')  # Make sure this line has url_prefix
    app.register_blueprint(chatbot_bp)
    