import os
import uuid
from datetime import datetime, timedelta
from fastapi import Depends

from jose import JWTError, jwt
from passlib.context import CryptContext

from backend.models import User


# Password hashing
# schemes order matters: argon2 first for new hashes, bcrypt for legacy verification
pwd_context = CryptContext(schemes=["bcrypt", "argon2"], deprecated="auto", default="argon2")


def verify_password(plain_password, hashed_password):
    """Verify a plain password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password):
    """Hash a password using Argon2."""
    return pwd_context.hash(password)


# JWT settings
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Environment configuration
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
DEFAULT_SECRETS = {"dev-secret-change-in-production", "your-secret-key-change-in-production", ""}

if ENVIRONMENT == "production":
    if not SECRET_KEY or SECRET_KEY in DEFAULT_SECRETS:
        raise RuntimeError("SECRET_KEY must be set to a strong secret in production environment")


def create_access_token(data: dict, expires_delta: timedelta = None):
    """Create a JWT access token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def decode_token(token: str):
    """Decode and verify JWT token."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None


def authenticate_user(username: str, password: str, db_session):
    """Authenticate a user by username and password."""
    user = db_session.query(User).filter(User.username == username).first()
    if not user:
        return False
    if not verify_password(password, user.hashed_password):
        return False
    return user


def get_user_id_from_token(token: str):
    """Extract user ID from JWT token payload."""
    payload = decode_token(token)
    if payload is None:
        return None
    user_id: str = payload.get("sub")
    if user_id is None:
        return None
    return user_id


def get_current_user(db, token: str):
    """Get current user from JWT token."""
    user_id = get_user_id_from_token(token)
    if user_id is None:
        return None
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        return None
    return user