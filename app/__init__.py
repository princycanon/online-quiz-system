"""Application factory for the quiz system."""

import os

from flask import Flask, redirect, url_for

from app.extensions import db


def create_app(config=None):
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.getenv("SECRET_KEY") or os.urandom(32),
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///quiz.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )
    if config:
        app.config.update(config)

    db.init_app(app)

    from app.auth.routes import auth_bp
    from app.admin.routes import admin_bp
    from app.student.routes import student_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(student_bp)

    @app.route("/")
    def index():
        return redirect(url_for("auth.login"))

    with app.app_context():
        db.create_all()

    @app.cli.command("create-admin")
    def create_admin():
        """Create an admin interactively from environment variables."""
        import getpass

        from app.models import User

        name = input("Name: ").strip()
        email = input("Email: ").strip().lower()
        password = getpass.getpass("Password: ")
        if not name or "@" not in email or len(password) < 8:
            raise RuntimeError("A valid name, email, and 8-character password are required.")
        if db.session.scalar(db.select(User).where(User.email == email)):
            raise RuntimeError("An account with that email already exists.")
        user = User(name=name, email=email, role="admin")
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        print("Admin created.")

    return app
