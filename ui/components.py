import streamlit as st
from pathlib import Path
from spotify_auth import get_authorization_url


def load_css():
    css_path = Path(__file__).parent / "style.css"

    with open(css_path, "r", encoding="utf-8") as f:
        st.html(f"<style>{f.read()}</style>")


def render_sidebar():

    with st.sidebar:

        st.html("""
        <div class="sidebar-brand">
            <div class="brand-icon">◉</div>
            <div>
                <div class="brand-name">Zeni</div>
                <div class="brand-subtitle">Personal AI Agent</div>
            </div>
        </div>
        """)

        st.divider()

        ##spotify connect button

        # Spotify

        if st.session_state.spotify_token is None:

            if st.button(
                    "Connect Spotify",
                    use_container_width=True
            ):
                url, state = get_authorization_url(
                    st.session_state.session_id
                )

                st.session_state.spotify_state = state

                st.markdown(
                    f'<meta http-equiv="refresh" content="0; url={url}">',
                    unsafe_allow_html=True
                )

        else:

            st.html("""
            <div class="spotify-status">
                <span class="spotify-dot"></span>
                <div>
                    <div class="spotify-title">Spotify Connected</div>
                    <div class="spotify-subtitle">Ready to control playback</div>
                </div>
            </div>
            """)
            if st.button("Disconnect Spotify", use_container_width=True):
                st.session_state.spotify_token = None
                st.rerun()

        ## new chat button

        if st.button("＋  New Chat", use_container_width=True):
            st.session_state.messages = []
            st.session_state.session_id = str(__import__("uuid").uuid4())

            # Reset quick actions
            st.session_state.quick_action_selected = False
            st.session_state.quick_action_prompt = None

            st.rerun()

        st.html('<div class="sidebar-section">TOOLS</div>')

        st.markdown("🌐  Web Search")
        st.markdown("▶️  YouTube")
        st.markdown("📅  Google Calendar")
        st.markdown("🧮  Calculator")
        st.markdown("🎞️  Giphy")
        st.markdown("🎵  Spotify")

        st.html('<div class="sidebar-section">SYSTEM</div>')

        st.html("""
        <div class="system-item">
            <span class="online-dot"></span>
            Agent Online
        </div>
        """)

        st.markdown("🧠  Gemini")


def render_header():

    st.html("""
    <div class="zeni-header">

        <div class="zeni-orb">
            <div class="orb-core"></div>
        </div>

        <div class="zeni-name">
            Zeni
        </div>

        <div class="zeni-subtitle">
            Your personal AI agent
        </div>

        <div class="status">
            <span class="status-dot"></span>
            Online
        </div>

    </div>
    """)


def render_quick_actions():

    if st.session_state.get("quick_action_selected", False):
        return

    st.html("""
    <div class="section-title">
        What would you like to do?
    </div>
    """)

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("🔎  Research", use_container_width=True):
            st.session_state.quick_action_prompt = (
                "Research the latest important news and tell me what's happening."
            )
            st.session_state.quick_action_selected = True
            st.rerun()

    with col2:
        if st.button(
                "YouTube",
                icon=":material/youtube_activity:",
                use_container_width=True
        ):
            st.session_state.quick_action_prompt = (
                "Find some useful YouTube videos for me."
            )
            st.session_state.quick_action_selected = True
            st.rerun()

    with col3:
        if st.button("📅  Plan my day", use_container_width=True):
            st.session_state.quick_action_prompt = (
                "Help me plan my day."
            )
            st.session_state.quick_action_selected = True
            st.rerun()