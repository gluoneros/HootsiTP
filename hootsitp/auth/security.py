import bcrypt
from flask import current_app


def hash_password(plain: str) -> str:
    rounds = int(current_app.config["BCRYPT_LOG_ROUNDS"])
    hashed = bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt(rounds=rounds))
    return hashed.decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except (AttributeError, TypeError, ValueError):
        return False
