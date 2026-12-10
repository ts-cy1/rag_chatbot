import json

import streamlit as st
import requests


API_URL = "http://127.0.0.1:8000"


def stream_chatbot_response(question: str):

    with requests.post(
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




st.set_page_config(
    page_title="Multi-Agent RAG Chatbot",
    page_icon="🤖",
    layout="wide"
)

st.title("Multi-Agent RAG Chatbot")

st.caption(
    "Powered by LlamaIndex, Ollama and ChromaDB"
)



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


        except requests.exceptions.HTTPError as error:

            status_placeholder.empty()

            response_placeholder.empty()

            st.error(
                f"Backend error: {error.response.status_code}"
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