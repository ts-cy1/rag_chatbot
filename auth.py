import secrets
import time
from fastapi import Request, HTTPException

import os
import jwt

from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

from authorization import (
    get_user_by_username,
    verify_password
)

load_dotenv()

JWT_SECRET_KEY = os.environ["JWT_SECRET_KEY"]
JWT_ALGORITHM = os.environ["JWT_ALGORITHM"]
ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"]
)
JWT_ISSUER = os.environ["JWT_ISSUER"]
JWT_AUDIENCE = os.environ["JWT_AUDIENCE"]

if JWT_ALGORITHM != "HS256":
    raise ValueError("Unsupported JWT algorithm")

if len(JWT_SECRET_KEY.encode("utf-8")) < 32:
    raise ValueError("JWT secret key is too short")

if ACCESS_TOKEN_EXPIRE_MINUTES <= 0:
    raise ValueError("Token expiration must be positive")

ACCESS_TOKEN_COOKIE_NAME = "access_token"

ACCESS_TOKEN_DURATION = ACCESS_TOKEN_EXPIRE_MINUTES * 60

REVOKED_TOKENS: dict[str, int] = {}

USERS = {
    "rahul": {
        "user_id": "USER001",
        "password": "Rahul@123"
    },
    "amit": {
        "user_id": "USER002",
        "password": "Amit@123"
    }
}



def authenticate_user(username: str, password: str):

    user = get_user_by_username(username)

    if user is None:
        return None

    if not verify_password(
        password,
        user["password_hash"]
    ):
        return None

    return {
        "user_id": user["user_id"],
        "username": user["username"]
    }

def create_access_token(user: dict) -> str:
    now = datetime.now(timezone.utc)

    payload = {
        "sub": user["user_id"],
        "username": user["username"],
        "iat": now,
        "exp": now + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        ),
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE,
        "jti": secrets.token_urlsafe(32),
        "token_type": "access"
    }

    token = jwt.encode(
        payload,
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM
    )

    return token

def cleanup_revoked_tokens():
    current_time = time.time()

    expired_tokens = [
        token_id
        for token_id, expires_at in REVOKED_TOKENS.items()
        if expires_at <= current_time
    ]

    for token_id in expired_tokens:
        REVOKED_TOKENS.pop(token_id, None)

def is_token_revoked(token_id: str) -> bool:
    cleanup_revoked_tokens()

    return token_id in REVOKED_TOKENS


def verify_access_token(token: str) -> dict:
    payload = jwt.decode(
        token,
        JWT_SECRET_KEY,
        algorithms=[JWT_ALGORITHM],
        issuer=JWT_ISSUER,
        audience=JWT_AUDIENCE,
        options={
            "require": [
                "sub",
                "username",
                "iat",
                "exp",
                "iss",
                "aud",
                "jti",
                "token_type"
            ]
        }
    )

    if payload["token_type"] != "access":
        raise jwt.InvalidTokenError(
            "Invalid token type"
        )

    if not isinstance(payload["username"], str):
        raise jwt.InvalidTokenError(
            "Invalid username claim"
        )

    if not isinstance(payload["jti"], str) or not payload["jti"]:
        raise jwt.InvalidTokenError(
            "Invalid token ID"
        )

    if not isinstance(payload["sub"], str) or not payload["sub"]:
        raise jwt.InvalidTokenError(
            "Invalid user ID"
        )

    if is_token_revoked(payload["jti"]):
        raise jwt.InvalidTokenError(
            "Access token has been revoked"
        )

    return payload


def revoke_access_token(token: str) -> bool:
    try:
        payload = verify_access_token(token)

    except jwt.InvalidTokenError:
        return False

    REVOKED_TOKENS[payload["jti"]] = payload["exp"]

    print(
        f"[TOKEN REVOKED] User: {payload['username']}",
        flush=True
    )

    print(
        f"[REVOKED TOKENS COUNT] {len(REVOKED_TOKENS)}",
        flush=True
    )

    return True



async def get_current_user(request: Request):
    token = request.cookies.get(ACCESS_TOKEN_COOKIE_NAME)

    if not token:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    try:
        payload = verify_access_token(token)

    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=401,
            detail="Access token expired"
        )

    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Invalid access token"
        )

    return {
        "user_id": payload["sub"],
        "username": payload["username"]
    }