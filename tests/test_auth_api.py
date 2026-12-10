import requests

BASE_URL = "http://127.0.0.1:8000"


def main():

    with requests.Session() as rahul, requests.Session() as amit:

        # Login both users
        response = rahul.post(
            f"{BASE_URL}/login",
            json={
                "username": "rahul",
                "password": "Rahul@123"
            },
            timeout=10
        )

        assert response.status_code == 200

        response = amit.post(
            f"{BASE_URL}/login",
            json={
                "username": "amit",
                "password": "Amit@123"
            },
            timeout=10
        )

        assert response.status_code == 200

        print("[PASS] Both users logged in")

        # Verify independent cookies
        rahul_token = rahul.cookies.get("session_id")
        amit_token = amit.cookies.get("session_id")

        assert rahul_token is not None
        assert amit_token is not None
        assert rahul_token != amit_token

        print("[PASS] Unique session cookies")

        # Verify user identities
        response = rahul.get(f"{BASE_URL}/me", timeout=10)
        assert response.status_code == 200
        assert response.json()["user_id"] == "USER001"

        response = amit.get(f"{BASE_URL}/me", timeout=10)
        assert response.status_code == 200
        assert response.json()["user_id"] == "USER002"

        print("[PASS] Independent user identities")

        # Logout Rahul
        response = rahul.post(
            f"{BASE_URL}/logout",
            timeout=10
        )

        assert response.status_code == 200
        assert rahul.cookies.get("session_id") is None

        print("[PASS] Rahul logged out and cookie removed")

        # Verify Rahul cannot access protected endpoints
        assert rahul.get(
            f"{BASE_URL}/me", timeout=10
        ).status_code == 401

        print("[PASS] Logged-out user rejected")

        # Verify old token is invalid on the server
        response = requests.get(
            f"{BASE_URL}/me",
            cookies={"session_id": rahul_token},
            timeout=10
        )

        assert response.status_code == 401

        print("[PASS] Old session token invalidated")

        # Verify Amit remains authenticated
        response = amit.get(f"{BASE_URL}/me", timeout=10)

        assert response.status_code == 200
        assert response.json()["user_id"] == "USER002"

        print("[PASS] Amit remains authenticated")

        amit.post(f"{BASE_URL}/logout", timeout=10).raise_for_status()

    print("\nAll API authentication tests passed.")


if __name__ == "__main__":
    main()