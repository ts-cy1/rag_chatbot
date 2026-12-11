
import os
import base64
import json
import secrets
import jwt

from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

load_dotenv()


# ==========================================
# 1. JWT Configuration
# ==========================================

SECRET_KEY = os.environ["JWT_SECRET_KEY"]
ALGORITHM = os.environ["JWT_ALGORITHM"]
EXPIRE_MINUTES = int(os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"])
ISSUER = os.environ["JWT_ISSUER"]
AUDIENCE = os.environ["JWT_AUDIENCE"]


# ==========================================
# 2. Token Verification Function
# ==========================================

def verify_token(token):
    return jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
        issuer=ISSUER,
        audience=AUDIENCE,
        options={
            "require": ["sub", "iat", "exp", "iss", "aud"]
        }
    )


# ==========================================
# 3. Create JWT Payload
# ==========================================

now = datetime.now(timezone.utc)

payload = {
    "sub": "USER001",
    "username": "rahul",
    "iat": now,
    "exp": now + timedelta(minutes=EXPIRE_MINUTES),
    "iss": ISSUER,
    "aud": AUDIENCE
}


# ==========================================
# 4. Generate JWT
# ==========================================

token = jwt.encode(
    payload,
    SECRET_KEY,
    algorithm=ALGORITHM
)

assert len(token.split(".")) == 3

print("[PASS] JWT generated successfully")
print("Token segments:", len(token.split(".")))


# ==========================================
# 5. Test Valid Token
# ==========================================

decoded_payload = verify_token(token)

assert decoded_payload["sub"] == "USER001"
assert decoded_payload["username"] == "rahul"

print("[PASS] JWT verified successfully")
print("Decoded payload:", decoded_payload)


# ==========================================
# 6. Test Expired Token
# ==========================================

expired_payload = payload.copy()

expired_payload["iat"] = now - timedelta(minutes=30)
expired_payload["exp"] = now - timedelta(minutes=1)

expired_token = jwt.encode(
    expired_payload,
    SECRET_KEY,
    algorithm=ALGORITHM
)

try:
    verify_token(expired_token)
    raise AssertionError("Expired token was accepted")

except jwt.ExpiredSignatureError:
    print("[PASS] Expired token rejected")


# ==========================================
# 7. Test Incorrect Signing Key
# ==========================================

wrong_key = secrets.token_hex(32)

invalid_token = jwt.encode(
    payload,
    wrong_key,
    algorithm=ALGORITHM
)

try:
    verify_token(invalid_token)
    raise AssertionError("Incorrect signature was accepted")

except jwt.InvalidSignatureError:
    print("[PASS] Incorrect signing key rejected")


# ==========================================
# 8. Test Tampered Payload
# ==========================================

header, encoded_payload, signature = token.split(".")

tampered_payload = decoded_payload.copy()

tampered_payload["sub"] = "USER002"
tampered_payload["username"] = "amit"

modified_payload = base64.urlsafe_b64encode(
    json.dumps(tampered_payload).encode("utf-8")
).decode("utf-8").rstrip("=")

tampered_token = f"{header}.{modified_payload}.{signature}"

try:
    verify_token(tampered_token)
    raise AssertionError("Tampered token was accepted")

except jwt.InvalidSignatureError:
    print("[PASS] Tampered payload rejected")


# ==========================================
# 9. Test Incorrect Issuer
# ==========================================

invalid_issuer_payload = payload.copy()

invalid_issuer_payload["iss"] = "another-application"

invalid_issuer_token = jwt.encode(
    invalid_issuer_payload,
    SECRET_KEY,
    algorithm=ALGORITHM
)

try:
    verify_token(invalid_issuer_token)
    raise AssertionError("Incorrect issuer was accepted")

except jwt.InvalidIssuerError:
    print("[PASS] Incorrect issuer rejected")


# ==========================================
# 10. Test Incorrect Audience
# ==========================================

invalid_audience_payload = payload.copy()

invalid_audience_payload["aud"] = "another-api"

invalid_audience_token = jwt.encode(
    invalid_audience_payload,
    SECRET_KEY,
    algorithm=ALGORITHM
)

try:
    verify_token(invalid_audience_token)
    raise AssertionError("Incorrect audience was accepted")

except jwt.InvalidAudienceError:
    print("[PASS] Incorrect audience rejected")


# ==========================================
# 11. Test Missing Expiration Claim
# ==========================================

missing_exp_payload = payload.copy()

missing_exp_payload.pop("exp")

missing_exp_token = jwt.encode(
    missing_exp_payload,
    SECRET_KEY,
    algorithm=ALGORITHM
)

try:
    verify_token(missing_exp_token)
    raise AssertionError("Token without expiry was accepted")

except jwt.MissingRequiredClaimError:
    print("[PASS] Missing expiration claim rejected")


# ==========================================
# 12. Final Result
# ==========================================

print("\nAll JWT security tests passed.")
