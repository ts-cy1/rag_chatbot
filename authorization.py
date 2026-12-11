
import os
import sqlite3

from pathlib import Path
from contextlib import closing

import hashlib
import secrets


DEFAULT_AUTH_DB_PATH = (
    Path(os.getenv("LOCALAPPDATA", str(Path.home())))
    / "rag_chatbot"
    / "authorization.db"
)

AUTH_DB_PATH = Path(
    os.getenv("AUTH_DB_PATH", str(DEFAULT_AUTH_DB_PATH))
)

PASSWORD_ITERATIONS = 600_000

DEFAULT_USERS = [
    ("USER001", "rahul", "Rahul@123"),
    ("USER002", "amit", "Amit@123")
]


DOCUMENT_PERMISSIONS = [
    ("USER001", "DOC001"),
    ("USER001", "DOC002"),
    ("USER001", "DOC004"),

    ("USER002", "DOC003"),
    ("USER002", "DOC005"),
    ("USER002", "DOC006"),
]


def get_connection():

    AUTH_DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    return sqlite3.connect(str(AUTH_DB_PATH))


def hash_password(password: str) -> str:

    salt = secrets.token_bytes(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PASSWORD_ITERATIONS
    )

    return (
        f"{PASSWORD_ITERATIONS}$"
        f"{salt.hex()}$"
        f"{password_hash.hex()}"
    )


def verify_password(
    password: str,
    stored_hash: str
) -> bool:

    iterations, salt, expected_hash = (
        stored_hash.split("$")
    )

    calculated_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        int(iterations)
    )

    return secrets.compare_digest(
        calculated_hash.hex(),
        expected_hash
    )



def initialize_authorization_db():

    with closing(get_connection()) as connection:

        with connection:

            connection.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL
                )
            """)

            for user_id, username, password in DEFAULT_USERS:

                connection.execute("""
                    INSERT OR IGNORE INTO users (
                        user_id,
                        username,
                        password_hash
                    )
                    VALUES (?, ?, ?)
                """, (
                    user_id,
                    username,
                    hash_password(password)
                ))

            connection.execute("""
                CREATE TABLE IF NOT EXISTS document_permissions (
                    user_id TEXT NOT NULL,
                    document_id TEXT NOT NULL,

                    PRIMARY KEY (user_id, document_id)
                )
            """)

            connection.execute(
                "DELETE FROM document_permissions"
            )

            connection.executemany("""
                INSERT INTO document_permissions
                (user_id, document_id)
                VALUES (?, ?)
            """, DOCUMENT_PERMISSIONS)



def get_authorized_document_ids(user_id: str) -> list[str]:

    if not user_id:
        return []

    with closing(get_connection()) as connection:

        cursor = connection.execute("""
            SELECT document_id
            FROM document_permissions
            WHERE user_id = ?
            ORDER BY document_id
        """, (user_id,))

        return [row[0] for row in cursor.fetchall()]


def is_document_authorized(
    user_id: str,
    document_id: str
) -> bool:

    if not user_id or not document_id:
        return False

    with closing(get_connection()) as connection:

        cursor = connection.execute("""
            SELECT 1
            FROM document_permissions
            WHERE user_id = ?
            AND document_id = ?
        """, (user_id, document_id))

        return cursor.fetchone() is not None


def filter_authorized_documents(
    user_id: str,
    document_ids: list[str]
) -> list[str]:

    authorized_ids = set(
        get_authorized_document_ids(user_id)
    )

    return [
        document_id
        for document_id in document_ids
        if document_id in authorized_ids
    ]


async def get_authorized_scope(
    ctx,
    requested_ids: list[str] | None = None
) -> list[str]:

    user_id = await ctx.store.get(
        "user_id",
        default=None
    )

    if not user_id:
        raise PermissionError("Authenticated user required")

    authorized_ids = await ctx.store.get(
        "authorized_document_ids",
        default=[]
    )

    if requested_ids is None:
        return list(authorized_ids)

    authorized_set = set(authorized_ids)

    return [
        document_id
        for document_id in requested_ids
        if document_id in authorized_set
    ]

def get_user_by_username(username: str):

    with closing(get_connection()) as connection:

        connection.row_factory = sqlite3.Row

        cursor = connection.execute("""
            SELECT user_id, username, password_hash
            FROM users
            WHERE username = ?
        """, (username,))

        user = cursor.fetchone()

        return dict(user) if user else None