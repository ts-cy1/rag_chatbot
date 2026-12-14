import time
import uuid
import requests


BASE_URL = "http://127.0.0.1:8000"

session = requests.Session()

idempotency_key = str(uuid.uuid4())

file_name = "timeout_test.txt"

file_content = (
    "Distributed systems use multiple computers "
    "to coordinate and perform tasks. "
    "Idempotency ensures repeated requests "
    "do not produce duplicate side effects. "
) * 50

file_content = file_content.encode("utf-8")


# 1. Authenticate

response = session.post(
    f"{BASE_URL}/login",
    json={
        "username": "rahul",
        "password": "Rahul@123"
    },
    timeout=10
)

assert response.status_code == 200

print("PASS: User authenticated")


# 2. Send upload request with a short timeout

headers = {
    "Idempotency-Key": idempotency_key
}

try:

    response = session.post(
        f"{BASE_URL}/upload",
        headers=headers,
        files={
            "file": (
                file_name,
                file_content,
                "text/plain"
            )
        },
        timeout=2
    )

except requests.exceptions.ReadTimeout:

    print("PASS: Client request timed out")

else:

    print("HTTP status:", response.status_code)
    print("Response body:", response.text)

    raise AssertionError(
        "Expected an HTTP read timeout"
    )


# 3. Retry using the SAME idempotency key

response = session.post(
    f"{BASE_URL}/upload",
    headers=headers,
    files={
        "file": (
            file_name,
            file_content,
            "text/plain"
        )
    },
    timeout=15
)

assert response.status_code == 202, response.text

job = response.json()

assert job["created"] is False

job_id = job["job_id"]

document_id = job["document_id"]

print("PASS: Retry returned existing job")

print("Job ID:", job_id)

print("Document ID:", document_id)


# 4. Wait for background processing

deadline = time.monotonic() + 120

while time.monotonic() < deadline:

    response = session.get(
        f"{BASE_URL}/upload/{job_id}",
        timeout=10
    )

    assert response.status_code == 200

    status = response.json()

    print("Current status:", status["status"])

    if status["status"] == "COMPLETED":
        break

    if status["status"] == "FAILED":

        raise AssertionError(
            "Document processing failed"
        )

    time.sleep(1)

else:

    raise AssertionError(
        "Worker did not complete within 120 seconds"
    )

print("PASS: Worker completed timed-out upload")


# 5. Verify only one processing attempt

assert status["attempts"] == 1

print("PASS: Document processed only once")


# 6. Retry after completion

response = session.post(
    f"{BASE_URL}/upload",
    headers=headers,
    files={
        "file": (
            file_name,
            file_content,
            "text/plain"
        )
    },
    timeout=15
)

assert response.status_code == 202

duplicate = response.json()

assert duplicate["job_id"] == job_id

assert duplicate["document_id"] == document_id

assert duplicate["created"] is False

assert duplicate["status"] == "COMPLETED"

print("PASS: Completed job reused")


# 7. Verify conflicting content is rejected

response = session.post(
    f"{BASE_URL}/upload",
    headers=headers,
    files={
        "file": (
            file_name,
            b"Different document content",
            "text/plain"
        )
    },
    timeout=15
)

assert response.status_code == 409

print("PASS: Conflicting upload rejected")


session.close()

print("\nALL 7 HTTP TIMEOUT TESTS PASSED")