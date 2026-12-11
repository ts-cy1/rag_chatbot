
import requests

BASE_URL = "http://127.0.0.1:8000"
COOKIE_NAME = "access_token"
TIMEOUT = 10


with requests.Session() as rahul, requests.Session() as amit:

    # 1. Test unauthenticated access

    response = rahul.get(
        f"{BASE_URL}/me",
        timeout=TIMEOUT
    )

    assert response.status_code == 401

    print("[PASS] Unauthenticated access rejected")


    # 2. Test incorrect credentials

    response = rahul.post(
        f"{BASE_URL}/login",
        json={
            "username": "rahul",
            "password": "incorrect-password"
        },
        timeout=TIMEOUT
    )

    assert response.status_code == 401

    print("[PASS] Invalid credentials rejected")


    # 3. Login both users

    rahul_response = rahul.post(
        f"{BASE_URL}/login",
        json={
            "username": "rahul",
            "password": "Rahul@123"
        },
        timeout=TIMEOUT
    )

    amit_response = amit.post(
        f"{BASE_URL}/login",
        json={
            "username": "amit",
            "password": "Amit@123"
        },
        timeout=TIMEOUT
    )

    assert rahul_response.status_code == 200
    assert amit_response.status_code == 200

    print("[PASS] Both users logged in")


    # 4. Extract JWT cookies

    rahul_token = rahul.cookies.get(COOKIE_NAME)
    amit_token = amit.cookies.get(COOKIE_NAME)

    assert rahul_token is not None
    assert amit_token is not None

    assert len(rahul_token.split(".")) == 3
    assert len(amit_token.split(".")) == 3

    assert rahul_token != amit_token

    print("[PASS] Independent JWT cookies generated")


    # 5. Verify independent user identities

    rahul_me = rahul.get(
        f"{BASE_URL}/me",
        timeout=TIMEOUT
    )

    amit_me = amit.get(
        f"{BASE_URL}/me",
        timeout=TIMEOUT
    )

    assert rahul_me.status_code == 200
    assert amit_me.status_code == 200

    assert rahul_me.json()["user_id"] == "USER001"
    assert amit_me.json()["user_id"] == "USER002"

    assert rahul_me.json()["username"] == "rahul"
    assert amit_me.json()["username"] == "amit"

    print("[PASS] Independent user identities verified")


    # 6. Logout Rahul

    response = rahul.post(
        f"{BASE_URL}/logout",
        timeout=TIMEOUT
    )

    assert response.status_code == 200
    assert rahul.cookies.get(COOKIE_NAME) is None

    print("[PASS] Rahul logged out and cookie removed")


    # 7. Verify logged-out user is rejected

    response = rahul.get(
        f"{BASE_URL}/me",
        timeout=TIMEOUT
    )

    assert response.status_code == 401

    print("[PASS] Logged-out user rejected")


    # 8. Attempt to replay Rahul's revoked JWT

    response = requests.get(
        f"{BASE_URL}/me",
        cookies={
            COOKIE_NAME: rahul_token
        },
        timeout=TIMEOUT
    )

    assert response.status_code == 401

    print("[PASS] Revoked JWT replay rejected")


    # 9. Verify Amit remains authenticated

    response = amit.get(
        f"{BASE_URL}/me",
        timeout=TIMEOUT
    )

    assert response.status_code == 200
    assert response.json()["user_id"] == "USER002"

    print("[PASS] Amit remains authenticated")


    # 10. Login Rahul again

    response = rahul.post(
        f"{BASE_URL}/login",
        json={
            "username": "rahul",
            "password": "Rahul@123"
        },
        timeout=TIMEOUT
    )

    assert response.status_code == 200

    new_rahul_token = rahul.cookies.get(COOKIE_NAME)

    assert new_rahul_token is not None
    assert new_rahul_token != rahul_token

    response = rahul.get(
        f"{BASE_URL}/me",
        timeout=TIMEOUT
    )

    assert response.status_code == 200
    assert response.json()["user_id"] == "USER001"

    print("[PASS] Rahul logged in again with a new JWT")


    # 11. Verify old JWT remains revoked

    response = requests.get(
        f"{BASE_URL}/me",
        cookies={
            COOKIE_NAME: rahul_token
        },
        timeout=TIMEOUT
    )

    assert response.status_code == 401

    print("[PASS] Previous JWT remains revoked")


    # 12. Logout both users

    assert rahul.post(
        f"{BASE_URL}/logout",
        timeout=TIMEOUT
    ).status_code == 200

    assert amit.post(
        f"{BASE_URL}/logout",
        timeout=TIMEOUT
    ).status_code == 200

    assert rahul.get(
        f"{BASE_URL}/me",
        timeout=TIMEOUT
    ).status_code == 401

    assert amit.get(
        f"{BASE_URL}/me",
        timeout=TIMEOUT
    ).status_code == 401

    print("[PASS] Both users successfully logged out")


print("\nAll JWT API integration tests passed.")
