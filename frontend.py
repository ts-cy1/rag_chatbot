
import json
import os
import uuid
import hashlib

import streamlit as st
import requests


# ==========================================================
# CONFIGURATION
# ==========================================================

API_URL = os.getenv(
    "API_URL",
    "http://127.0.0.1:8000"
)

MAX_FILE_SIZE = 10 * 1024 * 1024

POLL_INTERVAL = 3

TERMINAL_STATUSES = {
    "COMPLETED",
    "FAILED"
}


# ==========================================================
# AUTHENTICATION
# ==========================================================

def login_user(username: str, password: str):

    response = st.session_state.http_session.post(
        f"{API_URL}/login",
        json={
            "username": username,
            "password": password
        },
        timeout=10
    )

    if response.status_code == 200:

        st.session_state.authenticated = True

        st.session_state.user = response.json()

        return True

    if response.status_code == 401:
        return False

    response.raise_for_status()


def clear_authentication():

    st.session_state.http_session.close()

    st.session_state.http_session = requests.Session()

    st.session_state.authenticated = False

    st.session_state.user = None

    st.session_state.messages = []

    st.session_state.upload_requests = {}

    st.session_state.pop("document_uploader", None)


def handle_expired_authentication():

    clear_authentication()

    st.session_state.auth_notice = (
        "Your session has expired or is invalid. "
        "Please log in again."
    )

    st.rerun(scope="app")


def validate_authentication() -> bool:

    response = st.session_state.http_session.get(
        f"{API_URL}/me",
        timeout=10
    )

    if response.status_code == 401:

        clear_authentication()

        return False

    response.raise_for_status()

    st.session_state.user = response.json()

    return True


def logout_user():

    response = st.session_state.http_session.post(
        f"{API_URL}/logout",
        timeout=10
    )

    if response.status_code != 401:
        response.raise_for_status()

    clear_authentication()

    st.rerun()


# ==========================================================
# DOCUMENT UPLOAD API
# ==========================================================

def upload_document(
    file_name: str,
    file_content: bytes,
    idempotency_key: str
):

    response = st.session_state.http_session.post(
        f"{API_URL}/upload",
        headers={
            "Idempotency-Key": idempotency_key
        },
        files={
            "file": (
                file_name,
                file_content,
                "application/octet-stream"
            )
        },
        timeout=(5, 30)
    )

    response.raise_for_status()

    return response.json()


def get_upload_status(job_id: str):

    response = st.session_state.http_session.get(
        f"{API_URL}/upload/{job_id}",
        timeout=(5, 10)
    )

    response.raise_for_status()

    return response.json()


# ==========================================================
# UPLOAD REQUEST MANAGEMENT
# ==========================================================

def get_upload_request(
    file_name: str,
    file_content: bytes
):

    file_hash = hashlib.sha256(
        file_content
    ).hexdigest()

    request_identifier = (
        file_name,
        file_hash
    )

    if request_identifier not in st.session_state.upload_requests:

        st.session_state.upload_requests[
            request_identifier
        ] = {
            "idempotency_key": str(uuid.uuid4()),
            "file_name": file_name,
            "file_hash": file_hash,
            "job_id": None,
            "document_id": None,
            "status": "NOT_SUBMITTED",
            "attempts": 0,
            "error_message": None,
            "communication_error": None
        }

    return st.session_state.upload_requests[
        request_identifier
    ]


def submit_upload(
    upload_request,
    file_content
):

    upload_request["status"] = "SUBMITTING"

    upload_request["communication_error"] = None

    try:

        result = upload_document(
            file_name=upload_request["file_name"],
            file_content=file_content,
            idempotency_key=upload_request["idempotency_key"]
        )

        upload_request["job_id"] = result["job_id"]

        upload_request["document_id"] = result["document_id"]

        upload_request["status"] = result["status"]

        upload_request["error_message"] = None

        return True

    except requests.exceptions.Timeout:

        upload_request["status"] = "UNKNOWN"

        upload_request["communication_error"] = (
            "The upload request timed out. "
            "The backend may already have accepted the document. "
            "Retrying will reuse the same request key."
        )

    except requests.exceptions.ConnectionError:

        upload_request["status"] = "UNKNOWN"

        upload_request["communication_error"] = (
            "The backend connection was interrupted. "
            "Retry using the same upload request."
        )

    except requests.exceptions.HTTPError as error:

        status_code = (
            error.response.status_code
            if error.response is not None
            else None
        )

        if status_code == 401:

            handle_expired_authentication()

        elif status_code == 409:

            upload_request["status"] = "REJECTED"

            upload_request["communication_error"] = (
                "The upload request conflicts with an existing request."
            )

        elif status_code == 413:

            upload_request["status"] = "REJECTED"

            upload_request["communication_error"] = (
                "The file exceeds the 10 MB limit."
            )

        elif status_code == 422:

            upload_request["status"] = "REJECTED"

            upload_request["communication_error"] = (
                "The uploaded file or request is invalid."
            )

        elif status_code == 403:

            upload_request["status"] = "REJECTED"

            upload_request["communication_error"] = (
                "You do not have permission to upload this document."
            )

        else:

            upload_request["status"] = "UNKNOWN"

            upload_request["communication_error"] = (
                "The backend could not confirm the upload. "
                "Retry using the same request key."
            )

    except requests.exceptions.RequestException:

        upload_request["status"] = "UNKNOWN"

        upload_request["communication_error"] = (
            "An unexpected communication error occurred."
        )

    except (ValueError, KeyError, TypeError):

        upload_request["status"] = "UNKNOWN"

        upload_request["communication_error"] = (
            "The backend returned an invalid upload response. "
            "Retry using the same request key."
        )

    return False


# ==========================================================
# UPLOAD STATUS MANAGEMENT
# ==========================================================

def refresh_upload_status(upload_request):

    job_id = upload_request["job_id"]

    if not job_id:
        return

    if upload_request["status"] in TERMINAL_STATUSES:
        return

    try:

        result = get_upload_status(job_id)

        upload_request["status"] = result["status"]

        upload_request["attempts"] = result["attempts"]

        upload_request["error_message"] = result.get(
            "error_message"
        )

        upload_request["communication_error"] = None

    except requests.exceptions.HTTPError as error:

        status_code = (
            error.response.status_code
            if error.response is not None
            else None
        )

        if status_code == 401:

            handle_expired_authentication()

        elif status_code == 404:

            upload_request["communication_error"] = (
                "The upload job is unavailable."
            )

        else:

            upload_request["communication_error"] = (
                "Unable to retrieve upload status."
            )

    except requests.exceptions.RequestException:

        upload_request["communication_error"] = (
            "Status temporarily unavailable. "
            "Polling will retry automatically."
        )

    except (ValueError, KeyError, TypeError):

        upload_request["communication_error"] = (
            "The backend returned an invalid status response."
        )


# ==========================================================
# UPLOAD STATUS DISPLAY
# ==========================================================

def display_upload_status(upload_request):

    status = upload_request["status"]

    if status == "COMPLETED":

        st.success(
            "Document indexed successfully."
        )

    elif status == "PROCESSING":

        st.info(
            "Worker is processing the document..."
        )

    elif status == "PENDING":

        st.info(
            "Document is waiting in the upload queue."
        )

    elif status == "SUBMITTING":

        st.info(
            "Submitting document..."
        )

    elif status == "FAILED":

        st.error(
            upload_request["error_message"]
            or "Document processing failed."
        )

    elif status == "UNKNOWN":

        st.warning(
            "Upload confirmation unavailable."
        )

    elif status == "REJECTED":

        st.error(
            "Upload request rejected."
        )

    if upload_request["communication_error"]:

        st.warning(
            upload_request["communication_error"]
        )

    if upload_request["job_id"]:

        st.caption(
            f"Job ID: {upload_request['job_id']}"
        )

    if upload_request["document_id"]:

        st.caption(
            f"Document ID: {upload_request['document_id']}"
        )

    if upload_request["attempts"] > 0:

        st.caption(
            f"Processing attempts: {upload_request['attempts']}"
        )


# ==========================================================
# AUTOMATIC STATUS POLLING
# ==========================================================

@st.fragment(run_every=POLL_INTERVAL)
def show_upload_history():

    st.subheader("Upload history")

    requests_history = (
        st.session_state.upload_requests
    )

    submitted_requests = [
        upload_request
        for upload_request in requests_history.values()
        if upload_request["status"] != "NOT_SUBMITTED"
    ]

    if not submitted_requests:

        st.caption(
            "No documents uploaded in this session."
        )

        return

    for upload_request in reversed(submitted_requests):

        refresh_upload_status(upload_request)

        with st.container(border=True):

            st.markdown(
                f"**{upload_request['file_name']}**"
            )

            display_upload_status(
                upload_request
            )


# ==========================================================
# DOCUMENT UPLOAD INTERFACE
# ==========================================================

def show_document_upload():

    st.subheader("Upload documents")

    st.caption(
        "Upload PDF or TXT documents to your private "
        "document collection."
    )

    uploaded_file = st.file_uploader(
        "Choose a document",
        type=["pdf", "txt"],
        accept_multiple_files=False,
        key="document_uploader"
    )

    st.caption(
        "Supported formats: PDF, TXT | Maximum size: 10 MB"
    )

    if uploaded_file is not None:

        if uploaded_file.size == 0:

            st.error(
                "Empty documents are not allowed."
            )

            return

        if uploaded_file.size > MAX_FILE_SIZE:

            st.error(
                "The document exceeds the 10 MB limit."
            )

            return

        file_content = uploaded_file.getvalue()

        file_name = uploaded_file.name

        upload_request = get_upload_request(
            file_name,
            file_content
        )

        st.caption(
            f"File size: {uploaded_file.size / 1024:.2f} KB"
        )

        status = upload_request["status"]

        if status == "NOT_SUBMITTED":

            if st.button(
                "Upload document",
                key="submit_document",
                type="primary",
                use_container_width=True
            ):

                with st.spinner(
                    "Submitting document..."
                ):

                    submit_upload(
                        upload_request,
                        file_content
                    )

                st.rerun()

        elif status in {
            "UNKNOWN",
            "SUBMITTING"
        }:

            st.warning(
                "The previous upload has not been confirmed. "
                "Retrying will not create another job "
                "if the original request was accepted."
            )

            if st.button(
                "Retry upload",
                key="retry_document",
                use_container_width=True
            ):

                with st.spinner(
                    "Recovering upload request..."
                ):

                    submit_upload(
                        upload_request,
                        file_content
                    )

                st.rerun()

        elif status in {
            "PENDING",
            "PROCESSING"
        }:

            st.info(
                "This document has already been submitted. "
                "Check the upload history below."
            )

        elif status == "COMPLETED":

            st.success(
                "This document has already been indexed."
            )

        elif status == "FAILED":

            st.error(
                "Document processing failed. "
                "The worker has stopped processing this job."
            )

        elif status == "REJECTED":

            st.error(
                upload_request["communication_error"]
                or "The upload was rejected."
            )


# ==========================================================
# CHAT STREAMING API
# ==========================================================

def stream_chatbot_response(question: str):

    with st.session_state.http_session.post(
        f"{API_URL}/chat/stream",
        json={
            "question": question
        },
        stream=True,
        timeout=(5, 620)
    ) as response:

        response.raise_for_status()

        for line in response.iter_lines(
            chunk_size=1
        ):

            if line:

                event = json.loads(line)

                yield event


# ==========================================================
# LOGIN INTERFACE
# ==========================================================

def show_login_page():

    st.title("Multi-Agent RAG Chatbot")

    st.caption(
        "Sign in to access your chatbot"
    )

    with st.form("login_form"):

        username = st.text_input(
            "Username"
        )

        password = st.text_input(
            "Password",
            type="password"
        )

        submitted = st.form_submit_button(
            "Login",
            use_container_width=True
        )

        if submitted:

            if not username.strip() or not password:

                st.warning(
                    "Please enter your credentials."
                )

                return

            try:

                if login_user(
                    username.strip(),
                    password
                ):

                    st.session_state.messages = []

                    st.session_state.upload_requests = {}

                    st.rerun()

                else:

                    st.error(
                        "Invalid username or password."
                    )

            except requests.exceptions.RequestException:

                st.error(
                    "Unable to complete login. "
                    "Check the backend."
                )


# ==========================================================
# CHAT INTERFACE
# ==========================================================

def show_chat_interface():

    for message in st.session_state.messages:

        with st.chat_message(
            message["role"]
        ):

            st.markdown(
                message["content"]
            )

    question = st.chat_input(
        "Ask a question about your documents"
    )

    if not question:
        return

    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):

        st.markdown(question)

    with st.chat_message("assistant"):

        status_placeholder = st.empty()

        response_placeholder = st.empty()

        full_answer = ""

        completed = False

        failed = False

        status_placeholder.caption(
            "Initializing workflow..."
        )

        try:

            for event in stream_chatbot_response(question):

                event_type = event["type"]

                # WORKFLOW STATUS

                if event_type == "status":

                    if "agent" in event:

                        status_placeholder.caption(
                            f"Active agent: {event['agent']}"
                        )

                    elif "tool" in event:

                        status_placeholder.caption(
                            f"Executing tool: {event['tool']}"
                        )

                    elif "completed_tool" in event:

                        status_placeholder.caption(
                            f"Completed: {event['completed_tool']}"
                        )

                # INCREMENTAL TEXT

                elif event_type == "delta":

                    full_answer += event["content"]

                    status_placeholder.caption(
                        "Generating provisional response..."
                    )

                    response_placeholder.markdown(
                        full_answer + "▌"
                    )

                # CLEAR PROVISIONAL TEXT

                elif event_type == "reset":

                    full_answer = ""

                    response_placeholder.empty()

                # FINAL RESPONSE

                elif event_type == "done":

                    full_answer = event["answer"]

                    response_placeholder.markdown(
                        full_answer
                    )

                    status_placeholder.empty()

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": full_answer
                    })

                    completed = True

                    break

                # BACKEND ERROR

                elif event_type == "error":

                    status_placeholder.empty()

                    response_placeholder.empty()

                    st.error(
                        event["message"]
                    )

                    failed = True

                    break

            if not completed and not failed:

                status_placeholder.empty()

                response_placeholder.empty()

                st.error(
                    "The stream ended before "
                    "the response completed."
                )

        except requests.exceptions.ConnectionError:

            status_placeholder.empty()

            response_placeholder.empty()

            st.error(
                "Unable to connect to the backend "
                "or the connection was interrupted."
            )

        except requests.exceptions.Timeout:

            status_placeholder.empty()

            response_placeholder.empty()

            st.error(
                "The backend took too long to respond."
            )

        except requests.exceptions.HTTPError as error:

            status_placeholder.empty()

            response_placeholder.empty()

            if (
                error.response is not None
                and error.response.status_code == 401
            ):

                handle_expired_authentication()

            else:

                st.error(
                    "The backend returned an HTTP error."
                )

        except requests.exceptions.RequestException:

            status_placeholder.empty()

            response_placeholder.empty()

            st.error(
                "An unexpected communication error occurred."
            )

        except (ValueError, KeyError, TypeError):

            status_placeholder.empty()

            response_placeholder.empty()

            st.error(
                "The backend returned an invalid streaming event."
            )


# ==========================================================
# STREAMLIT CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="Multi-Agent RAG Chatbot",
    page_icon="🤖",
    layout="wide"
)


# ==========================================================
# SESSION STATE INITIALIZATION
# ==========================================================

if "http_session" not in st.session_state:

    st.session_state.http_session = requests.Session()

if "authenticated" not in st.session_state:

    st.session_state.authenticated = False

if "user" not in st.session_state:

    st.session_state.user = None

if "messages" not in st.session_state:

    st.session_state.messages = []

if "upload_requests" not in st.session_state:

    st.session_state.upload_requests = {}


# ==========================================================
# AUTHENTICATION VALIDATION
# ==========================================================

if st.session_state.authenticated:

    try:

        if not validate_authentication():

            st.session_state.auth_notice = (
                "Your session has expired or is invalid. "
                "Please log in again."
            )

    except requests.exceptions.RequestException:

        st.error(
            "Unable to verify authentication. "
            "Please check the backend connection."
        )

        st.stop()


if not st.session_state.authenticated:

    notice = st.session_state.pop(
        "auth_notice",
        None
    )

    if notice:

        st.warning(notice)

    show_login_page()

    st.stop()


# ==========================================================
# MAIN APPLICATION
# ==========================================================

st.title(
    "Multi-Agent RAG Chatbot"
)

st.caption(
    "Powered by LlamaIndex, Groq and ChromaDB"
)


# ==========================================================
# SIDEBAR
# ==========================================================

with st.sidebar:

    st.subheader("Account")

    st.write(
        f"Logged in as: {st.session_state.user['username']}"
    )

    st.caption(
        f"User ID: {st.session_state.user['user_id']}"
    )

    if st.button(
        "Logout",
        use_container_width=True
    ):

        try:

            logout_user()

        except requests.exceptions.RequestException:

            st.error(
                "Logout failed. Please try again."
            )

    st.divider()

    show_document_upload()

    st.divider()

    show_upload_history()


# ==========================================================
# CHATBOT
# ==========================================================

show_chat_interface()
