import secrets
import time
from fastapi import Request, HTTPException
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

SESSIONS = {}

SESSION_DURATION = 3600
COOKIE_NAME = "session_id"

def authenticate_user(username: str, password: str):
    user = USERS.get(username)

    if user is None:
        return None

    if not secrets.compare_digest(
        user["password"].encode("utf-8"),
        password.encode("utf-8")
    ):
        return None

    return {
        "user_id": user["user_id"],
        "username": username
    }

def create_session(user: dict) -> str:
    session_id = secrets.token_urlsafe(32)

    SESSIONS[session_id] = {
        "user_id": user["user_id"],
        "username": user["username"],
        "expires_at": time.time() + SESSION_DURATION
    }

    return session_id

def get_session(session_id: str):
    session = SESSIONS.get(session_id)

    if session is None:
        return None

    if time.time() >= session["expires_at"]:
        SESSIONS.pop(session_id, None)
        return None

    return session

def delete_session(session_id: str):
    SESSIONS.pop(session_id, None)

async def get_current_user(request: Request):

    session_id = request.cookies.get(COOKIE_NAME)

    if not session_id:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    session = get_session(session_id)

    if session is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired session"
        )

    return {
        "user_id": session["user_id"],
        "username": session["username"]
    }