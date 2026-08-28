import os

from flask import Flask

from config import config_by_name
from app.extensions import db, csrf


def create_app(config_name=None):
    config_name = config_name or os.environ.get("FLASK_ENV", "development")

    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_by_name[config_name])

    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    csrf.init_app(app)

    from app.auth.routes import auth_bp
    from app.student.routes import student_bp
    from app.staff.routes import staff_bp
    from app.board.routes import board_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(student_bp, url_prefix="/student")
    app.register_blueprint(staff_bp, url_prefix="/staff")
    app.register_blueprint(board_bp)

    @app.route("/")
    def index():
        from flask import redirect, url_for

        return redirect(url_for("auth.login"))

    @app.errorhandler(404)
    def not_found(e):
        from flask import render_template

        return render_template("errors/404.html"), 404

    with app.app_context():
        db.create_all()
        from app.seed import seed_if_empty

        seed_if_empty()

    return app
