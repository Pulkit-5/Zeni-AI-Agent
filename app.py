import streamlit as st
import uuid

from agent import agent

from ui.components import (
    load_css,
    render_sidebar,
    render_header,
    render_quick_actions
)


st.set_page_config(
    page_title="Zeni AI",
    page_icon="◉",
    layout="wide"
)

load_css()
render_sidebar()


# -------------------------
# SESSION STATE
# -------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "quick_action_selected" not in st.session_state:
    st.session_state.quick_action_selected = False

if "quick_action_prompt" not in st.session_state:
    st.session_state.quick_action_prompt = None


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

        with st.spinner("Thinking..."):

            response = agent.run(
                prompt,
                session_id=st.session_state.session_id
            )

        st.markdown(response.content)

        if response.images:

            for image in response.images:

                if image.url:
                    st.image(image.url)

        if response.metrics:

            st.caption(
                f"Input: {response.metrics.input_tokens} tokens | "
                f"Output: {response.metrics.output_tokens} tokens | "
                f"Total: {response.metrics.total_tokens} tokens"
            )

    st.session_state.messages.append({
        "role": "assistant",
        "content": response.content
    })

