from agno.tools.giphy import GiphyTools
from config import GIPHY_API_KEY

giphy_tool = GiphyTools(
            limit=5,
            all=True,
            api_key=GIPHY_API_KEY
        )