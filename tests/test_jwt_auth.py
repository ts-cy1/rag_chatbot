
from auth import (
    authenticate_user,
    create_access_token,
    verify_access_token
)

from authorization import initialize_authorization_db

# Authenticate both users
initialize_authorization_db()
rahul = authenticate_user("rahul", "Rahul@123")
amit = authenticate_user("amit", "Amit@123")

assert rahul is not None
assert amit is not None

print("[PASS] Both users authenticated")


# Generate JWTs

rahul_token = create_access_token(rahul)
amit_token = create_access_token(amit)

assert rahul_token != amit_token

print("[PASS] Independent JWTs generated")


# Verify JWTs

rahul_payload = verify_access_token(rahul_token)
amit_payload = verify_access_token(amit_token)

assert rahul_payload["sub"] == "USER001"
assert amit_payload["sub"] == "USER002"

assert rahul_payload["username"] == "rahul"
assert amit_payload["username"] == "amit"

assert authenticate_user("rahul", "wrong-password") is None
print("[PASS] Incorrect password rejected")

assert authenticate_user("unknown-user", "password") is None
print("[PASS] Unknown user rejected")

print("[PASS] Independent user identities verified")


# Verify token types

assert rahul_payload["token_type"] == "access"
assert amit_payload["token_type"] == "access"

print("[PASS] Access token types verified")


# Verify unique token IDs

assert rahul_payload["jti"] != amit_payload["jti"]

print("[PASS] Unique token IDs verified")


# Generate another token for Rahul

second_rahul_token = create_access_token(rahul)

assert rahul_token != second_rahul_token

second_rahul_payload = verify_access_token(
    second_rahul_token
)

assert rahul_payload["jti"] != second_rahul_payload["jti"]

print("[PASS] Multiple logins generate unique tokens")


# Final result

print("\nAll JWT authentication tests passed.")
