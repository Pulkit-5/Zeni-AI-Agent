from agno.agent import Agent
from agno.models.google import Gemini
from config import GEMINI_API_KEY

router = Agent(
    name="Zeni Router",
    model=Gemini(
        id="gemini-3.5-flash-lite",
        api_key=GEMINI_API_KEY
    ),

    instructions=[
        "Classify the user's latest message.",
        "Recent conversation may be included. Use it only to understand the latest message.",
        "For follow-ups such as 'yes', 'play the second one' or 'skip it', return the tools needed to carry them out.",
        "Do not select a tool only because it was used earlier.",
        "Return ONLY the tool names.",
        "Available tools: web, youtube, calendar, calculator, giphy, spotify, none.",
        "Use none for normal conversation.",
        "If multiple tools are needed, separate them with commas.",
"Spotify handles: search, play, pause, resume, next, previous, volume, shuffle, repeat, current playback, queue, albums, artists, and playlists.",
        "Do not explain your answer."

    ]
)