from agno.agent import Agent
from agno.models.google import Gemini

from config import GEMINI_API_KEY
from instructions import instructions

from tools import calculator,calender,giphy,web,youtube,reasoning
from agno.db.sqlite import SqliteDb



agent = Agent(
    name="zeni",

    model=Gemini(
        id="gemini-3.5-flash-lite",
        api_key=GEMINI_API_KEY,
    ),

    db=SqliteDb(db_file="database/agno.db"),

    add_history_to_context=True,
    num_history_runs=3,
    read_chat_history=True,
    search_past_sessions=True,
    num_past_sessions_to_search=2,

    tools=[
        web.web_search_tool,
        youtube.youtube_tool,

        calender.calender_tool,

        calculator.calculator_tool,

        giphy.giphy_tool,
        reasoning.reasoning_tool
    ],

    instructions=instructions,

    markdown=True,
)