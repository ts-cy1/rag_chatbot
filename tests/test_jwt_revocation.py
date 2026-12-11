
import time
import jwt

from auth import (
    authenticate_user,
    create_access_token,
    verify_access_token,
    revoke_access_token,
    cleanup_revoked_tokens,
    REVOKED_TOKENS
)

from authorization import initialize_authorization_db

# 1. Authenticate both users
initialize_authorization_db()

rahul = authenticate_user("rahul", "Rahul@123")
amit = authenticate_user("amit", "Amit@123")

assert rahul is not None
assert amit is not None

print("[PASS] Both users authenticated")


# 2. Generate independent access tokens

rahul_token = create_access_token(rahul)
amit_token = create_access_token(amit)

rahul_payload = verify_access_token(rahul_token)
amit_payload = verify_access_token(amit_token)

assert rahul_payload["sub"] == "USER001"
assert amit_payload["sub"] == "USER002"

print("[PASS] Both access tokens verified")


# 3. Revoke Rahul's access token

assert revoke_access_token(rahul_token) is True

assert rahul_payload["jti"] in REVOKED_TOKENS

print("[PASS] Rahul's token revoked")


# 4. Attempt to reuse Rahul's revoked token

try:
    verify_access_token(rahul_token)

    raise AssertionError(
        "Revoked token was accepted"
    )

except jwt.InvalidTokenError:
    print("[PASS] Revoked token rejected")


# 5. Verify Amit remains authenticated

verified_amit = verify_access_token(amit_token)

assert verified_amit["sub"] == "USER002"

print("[PASS] Amit remains authenticated")


# 6. Rahul logs in again

new_rahul_token = create_access_token(rahul)

new_rahul_payload = verify_access_token(
    new_rahul_token
)

assert new_rahul_payload["sub"] == "USER001"

assert (
    new_rahul_payload["jti"]
    != rahul_payload["jti"]
)

print("[PASS] Rahul can log in again")


# 7. Attempt duplicate revocation

assert revoke_access_token(rahul_token) is False

print("[PASS] Duplicate revocation handled")


# 8. Test expired denylist entry cleanup

REVOKED_TOKENS["expired-test-token"] = int(
    time.time()
) - 60

cleanup_revoked_tokens()

assert "expired-test-token" not in REVOKED_TOKENS

assert rahul_payload["jti"] in REVOKED_TOKENS

print("[PASS] Expired revocation records cleaned")


# 9. Final result

print("\nAll JWT revocation tests passed.")
