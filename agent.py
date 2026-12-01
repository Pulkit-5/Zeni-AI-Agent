import re

from agno.agent import Agent
from agno.models.google import Gemini

from config import GEMINI_API_KEY
from instructions import instructions

from tools import calculator,calender,giphy,web,youtube,reasoning,spotify
from agno.db.sqlite import SqliteDb

import streamlit as st

TOOL_MAP = {
    "web": web.web_search_tool,
    "youtube": youtube.youtube_tool,
    "calendar": calender.calender_tool,
    "calculator": calculator.calculator_tool,
    "giphy": giphy.giphy_tool,
}

def get_zeni_agent(tools=None):

    return Agent(
        name="zeni",
        model=Gemini(
            id="gemini-3.5-flash-lite",
            api_key=GEMINI_API_KEY or st.secrets["GEMINI_API_KEY"],
        ),
        db=SqliteDb(db_file="database/agno.db"),

        add_history_to_context=True,
        num_history_runs=3,
        read_chat_history=True,
        enable_session_summaries=True,
        add_session_summary_to_context=True,
        search_past_sessions=True,
        num_past_sessions_to_search=2,

        tools=tools or [],

        instructions=instructions,
        markdown=True,
    )

from router import router

#helper for maintaing session id after spotify OAuth

def get_chat_messages(session_id):

    zeni = get_zeni_agent()

    # Restoring history is best-effort. Agno raises if the session has not
    # been saved yet, e.g. Spotify was connected before the first message.
    try:
        messages = zeni.get_chat_history(
            session_id=session_id
        )
    except Exception as e:
        # Expected on the first message of a chat, so not worth logging
        if "Session not found" not in str(e):
            print("Could not restore chat history:", e)
        return []

    return [
        {
            "role": message.role,
            "content": message.content
        }
        for message in messages
        if message.role in ("user", "assistant") and message.content
    ]


# Keeps the router's context small so it stays cheap
ROUTER_HISTORY_MESSAGES = 4
ROUTER_MESSAGE_CHARS = 400


def shorten(text):

    text = str(text)

    if len(text) <= ROUTER_MESSAGE_CHARS:
        return text

    # Keep both ends: replies often finish with a question ("Play it?")
    half = ROUTER_MESSAGE_CHARS // 2
    return f"{text[:half]} ... {text[-half:]}"


def build_router_input(prompt, history):

    if not history:
        return prompt

    recent = "\n".join(
        f"{message['role']}: {shorten(message['content'])}"
        for message in history[-ROUTER_HISTORY_MESSAGES:]
    )

    return f"Recent conversation:\n{recent}\n\nLatest message: {prompt}"


def parse_route(text):

    known = [*TOOL_MAP, "spotify"]
    words = re.findall(r"[a-z]+", (text or "").lower())

    return list(dict.fromkeys(word for word in words if word in known))


def run_zeni(prompt, session_id, status_placeholder=None):

    router_response = router.run(
        build_router_input(prompt, get_chat_messages(session_id))
    )

    selected = parse_route(router_response.content)
    route = ",".join(selected) or "none"

    status_messages = {
        "web": "Searching the web...",
        "youtube": "Finding YouTube videos...",
        "calendar": "Checking your calendar...",
        "calculator": "Calculating...",
        "giphy": "Finding a GIF...",
        "spotify": "Controlling Spotify...",
        "none": "Thinking..."
    }

    if status_placeholder:
        status_placeholder.markdown(
            f'<div class="tool-status">{status_messages.get(route, "Working...")}</div>',
            unsafe_allow_html=True
        )


    print("ROUTER:", route)

    if router_response.metrics:
        print("ROUTER TOKENS:", router_response.metrics.total_tokens)

    tools = []

    for tool in selected:

        if tool == "spotify":

            token = st.session_state.get("spotify_token")

            if token:
                tools.append(
                    spotify.SpotifyTools(token)
                )

        else:

            tools.append(TOOL_MAP[tool])

    zeni = get_zeni_agent(tools)

    print("REGISTERED TOOLS:", zeni.tools)

    return zeni.run(
        prompt,
        session_id=session_id
    )