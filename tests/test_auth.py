from auth import (
    authenticate_user,
    create_session,
    get_session,
    delete_session
)


def main():
    rahul = authenticate_user("rahul", "Rahul@123")
    amit = authenticate_user("amit", "Amit@123")

    assert rahul is not None
    assert amit is not None

    print("[PASS] Valid credentials")

    assert authenticate_user("rahul", "wrong") is None
    assert authenticate_user("unknown", "123") is None

    print("[PASS] Invalid credentials rejected")

    rahul_session = create_session(rahul)
    amit_session = create_session(amit)

    assert rahul_session != amit_session

    print("[PASS] Unique session tokens")

    assert get_session(rahul_session)["username"] == "rahul"
    assert get_session(amit_session)["username"] == "amit"

    print("[PASS] Independent user sessions")

    delete_session(rahul_session)

    assert get_session(rahul_session) is None
    assert get_session(amit_session) is not None

    print("[PASS] Session invalidation and isolation")

    delete_session(amit_session)

    print("\nAll authentication tests passed.")


if __name__ == "__main__":
    main()