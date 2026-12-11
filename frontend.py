import json
import os

import streamlit as st
import requests


API_URL = os.getenv(
    "API_URL",
    "http://127.0.0.1:8000"
)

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

    response.raise_for_status()

    clear_authentication()

    st.rerun()


def stream_chatbot_response(question: str):

    with st.session_state.http_session.post(
        f"{API_URL}/chat/stream",
        json={"question": question},
        stream=True,
        timeout=(5, 620)
    ) as response:

        response.raise_for_status()

        for line in response.iter_lines(chunk_size=1):

            if line:

                event = json.loads(line)

                yield event

def show_login_page():

    st.title("Multi-Agent RAG Chatbot")
    st.caption("Sign in to access your chatbot")

    with st.form("login_form"):

        username = st.text_input("Username")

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
                st.warning("Please enter your credentials.")
                return

            try:
                if login_user(username.strip(), password):
                    st.session_state.messages = []
                    st.rerun()
                else:
                    st.error("Invalid username or password.")

            except requests.exceptions.RequestException:
                st.error("Unable to complete login. Check the backend.")


st.set_page_config(
    page_title="Multi-Agent RAG Chatbot",
    page_icon="🤖",
    layout="wide"
)

if "http_session" not in st.session_state:
    st.session_state.http_session = requests.Session()

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if "user" not in st.session_state:
    st.session_state.user = None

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

st.title("Multi-Agent RAG Chatbot")

st.caption(
    "Powered by LlamaIndex, Groq and ChromaDB"
)

st.sidebar.subheader("Account")

st.sidebar.write(
    f"Logged in as: {st.session_state.user['username']}"
)

st.sidebar.caption(
    f"User ID: {st.session_state.user['user_id']}"
)

st.sidebar.divider()

if st.sidebar.button("Logout", use_container_width=True):

    try:
        logout_user()

    except requests.exceptions.RequestException:
        st.sidebar.error("Logout failed. Please try again.")



if "messages" not in st.session_state:

    st.session_state.messages = []


for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])




question = st.chat_input(
    "Ask a question about your documents"
)


if question:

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

                    st.error(event["message"])

                    failed = True

                    break


            if not completed and not failed:

                status_placeholder.empty()

                response_placeholder.empty()

                st.error(
                    "The stream ended before the response completed."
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


        except requests.exceptions.HTTPError as e:

            status_placeholder.empty()
            response_placeholder.empty()

            if (
                e.response is not None
                and e.response.status_code == 401
            ):
                clear_authentication()

                st.session_state.auth_notice = (
                    "Your session has expired or is invalid. "
                    "Please log in again."
                )

                st.rerun()

            else:
                failed = True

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