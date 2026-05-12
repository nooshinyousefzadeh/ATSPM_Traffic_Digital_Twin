from flask import Flask, jsonify
from flask_cors import CORS
import os

from core.config import settings
from app.routes import intersection_routes, atspm_routes
from core.database import init_db, db


def create_app(config=None) -> Flask:
                                  

    app = Flask(__name__)

                   
    app.config['SQLALCHEMY_DATABASE_URI'] = settings.DATABASE_URL
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['DEBUG'] = settings.DEBUG

                         
    init_db(app)

              
    CORS(app, origins=settings.CORS_ORIGINS, supports_credentials=True)

                         
    app.register_blueprint(intersection_routes.intersection_bp)
    app.register_blueprint(atspm_routes.atspm_bp)

                           
    @app.route('/health', methods=['GET'])
    def health_check():
        return jsonify({"status": "healthy", "version": settings.APP_VERSION})

    @app.route('/', methods=['GET'])
    def root():
        return jsonify({"message": f"Welcome to {settings.APP_NAME}"})

                                  
    @app.before_request
    def before_request():
        pass

    @app.teardown_appcontext
    def shutdown_session(exception=None):
        db.session.remove()

    return app


app = create_app()

if __name__ == '__main__':
    app.run(host=settings.HOST, port=settings.PORT, debug=settings.DEBUG)

