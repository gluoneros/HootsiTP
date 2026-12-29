import os


class Config:
    SECRET_KEY = None
    SQLALCHEMY_DATABASE_URI = None
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    BCRYPT_LOG_ROUNDS = int(os.environ.get("BCRYPT_LOG_ROUNDS", "12"))
    FLASK_ENV = os.environ.get("FLASK_ENV", "production")
    TESTING = os.environ.get("TESTING", "").lower() in {"1", "true", "yes"}

    @classmethod
    def load_environment(cls, app):
        # Resolve at factory time so environment changes made by a runner are honored.
        app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY")
        app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL")
        app.config["BCRYPT_LOG_ROUNDS"] = int(os.environ.get("BCRYPT_LOG_ROUNDS", "12"))
        app.config["FLASK_ENV"] = os.environ.get("FLASK_ENV", "production")
        app.config["TESTING"] = os.environ.get("TESTING", "").lower() in {"1", "true", "yes"}


class TestingConfig(Config):
    TESTING = True
