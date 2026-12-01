import streamlit as st
import uuid
import requests

from agent import run_zeni, get_chat_messages

from ui.components import (
    load_css,
    render_sidebar,
    render_header,
    render_quick_actions
)

from spotify_auth import get_authorization_url, exchange_code


st.set_page_config(
    page_title="Zeni AI",
    page_icon="◉",
    layout="wide"
)

# -------------------------
# SESSION STATE
# -------------------------

if "spotify_token" not in st.session_state:
    st.session_state.spotify_token = None

if "messages" not in st.session_state:
    st.session_state.messages = []

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "quick_action_selected" not in st.session_state:
    st.session_state.quick_action_selected = False

if "quick_action_prompt" not in st.session_state:
    st.session_state.quick_action_prompt = None


load_css()


# -------------------------
# SPOTIFY OAUTH CALLBACK
# -------------------------

if "code" in st.query_params or "error" in st.query_params:

    code = st.query_params.get("code")
    error = st.query_params.get("error")
    state = st.query_params.get("state")

    # Clear first: an authorization code only works once, so a reload
    # must never send it again
    st.query_params.clear()

    if error:
        st.warning("Spotify was not connected. Access was cancelled or denied.")

    else:
        try:
            token_data = exchange_code(code)

        except (requests.RequestException, ValueError) as e:
            print("Spotify connection failed:", e)
            st.error("Couldn't connect Spotify. Please click Connect Spotify to try again.")

        else:
            st.session_state.spotify_token = token_data

            # Restore the original Zeni session
            if state:
                st.session_state.session_id = state

            #code for maintaining session id after Oauth(after spotify connection mid conversation)
            if not st.session_state.messages:
                st.session_state.messages = get_chat_messages(
                    st.session_state.session_id
                )

            st.success("Spotify connected!")


# The token is emptied once it can no longer be refreshed
if st.session_state.spotify_token == {}:
    st.session_state.spotify_token = None


render_sidebar()


# -------------------------
# HEADER
# -------------------------

render_header()


# -------------------------
# QUICK ACTIONS
# -------------------------

if not st.session_state.messages:
    render_quick_actions()


# -------------------------
# CHAT HISTORY
# -------------------------

for message in st.session_state.messages:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# -------------------------
# INPUT
# -------------------------

user_input = st.chat_input("Ask Zeni anything...")


# -------------------------
# DETERMINE PROMPT
# -------------------------

if user_input:

    prompt = user_input

elif st.session_state.quick_action_prompt:

    prompt = st.session_state.quick_action_prompt
    st.session_state.quick_action_prompt = None

else:

    prompt = None


# -------------------------
# RUN AGENT
# -------------------------

if prompt:

    with st.chat_message("user", avatar="ui/assets/user_avatar.png"):
        st.markdown(prompt)

    st.session_state.messages.append({
        "role": "user",
        "content": prompt
    })

    with st.chat_message("assistant"):

        status_placeholder = st.empty()

        status_placeholder.markdown(
            '<div class="tool-status">Thinking...</div>',
            unsafe_allow_html=True
        )

        response = run_zeni(
            prompt,
            session_id=st.session_state.session_id,
            status_placeholder=status_placeholder
        )

        status_placeholder.empty()

        st.markdown(response.content)

        if response.images:

            for image in response.images:

                if image.url:
                    st.image(image.url)

        if response.metrics:
            st.markdown(
                f"""
                <div class="token-usage">
                    Input: {response.metrics.input_tokens} ·
                    Output: {response.metrics.output_tokens} ·
                    Total: {response.metrics.total_tokens} tokens
                </div>
                """,
                unsafe_allow_html=True
            )
    st.session_state.messages.append({
        "role": "assistant",
        "content": response.content
    })