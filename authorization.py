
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

            connection.executemany("""
                    INSERT OR IGNORE INTO document_permissions
                    (user_id, document_id)
                    VALUES (?, ?)
                """, DOCUMENT_PERMISSIONS)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS uploaded_documents (
                    document_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    file_name TEXT NOT NULL,
                    owner TEXT NOT NULL,
                    document_date TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    file_hash TEXT NOT NULL,
                    node_count INTEGER NOT NULL CHECK (node_count > 0),
                    created_at TEXT NOT NULL,

                    FOREIGN KEY (user_id)
                        REFERENCES users(user_id)
                )
            """)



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

def get_user_by_id(user_id: str):

    with closing(get_connection()) as connection:

        connection.row_factory = sqlite3.Row

        user = connection.execute("""
            SELECT user_id, username
            FROM users
            WHERE user_id = ?
        """, (user_id,)).fetchone()

        return dict(user) if user else None

def register_uploaded_document(
    job: dict,
    node_count: int
):

    if node_count <= 0:
        raise ValueError(
            "Document must contain indexed nodes."
        )

    with closing(get_connection()) as connection:

        connection.row_factory = sqlite3.Row

        with connection:

            connection.execute("BEGIN IMMEDIATE")

            user = connection.execute("""
                SELECT user_id, username
                FROM users
                WHERE user_id = ?
            """, (job["user_id"],)).fetchone()

            if user is None:
                raise PermissionError(
                    "Document uploader does not exist."
                )

            existing = connection.execute("""
                SELECT *
                FROM uploaded_documents
                WHERE document_id = ?
            """, (job["document_id"],)).fetchone()

            if existing is not None:

                expected = {
                    "user_id": job["user_id"],
                    "file_name": job["file_name"],
                    "file_hash": job["file_hash"],
                    "file_path": job["file_path"],
                    "node_count": node_count
                }

                for key, value in expected.items():

                    if existing[key] != value:

                        raise ValueError(
                            "Conflicting document registration."
                        )

            else:

                connection.execute("""
                    INSERT INTO uploaded_documents (
                        document_id,
                        user_id,
                        file_name,
                        owner,
                        document_date,
                        file_path,
                        file_hash,
                        node_count,
                        created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    job["document_id"],
                    job["user_id"],
                    job["file_name"],
                    user["username"],
                    job["created_at"][:10],
                    job["file_path"],
                    job["file_hash"],
                    node_count,
                    job["created_at"]
                ))

            connection.execute("""
                INSERT OR IGNORE INTO document_permissions (
                    user_id,
                    document_id
                )
                VALUES (?, ?)
            """, (
                job["user_id"],
                job["document_id"]
            ))

    return job["document_id"]

def get_uploaded_documents() -> list[dict]:

    with closing(get_connection()) as connection:

        connection.row_factory = sqlite3.Row

        rows = connection.execute("""
            SELECT
                document_id,
                file_name,
                owner,
                document_date
            FROM uploaded_documents
            ORDER BY created_at
        """).fetchall()

        return [
            dict(row)
            for row in rows
        ]


def get_uploaded_document(document_id: str):

    with closing(get_connection()) as connection:

        connection.row_factory = sqlite3.Row

        document = connection.execute("""
            SELECT *
            FROM uploaded_documents
            WHERE document_id = ?
        """, (document_id,)).fetchone()

        return dict(document) if document else None