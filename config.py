from dotenv import load_dotenv
import os

load_dotenv()

GEMINI_API_KEY = os.getenv("gemini_api_key")
GIPHY_API_KEY = os.getenv("giphy_api_key")
CLIENT_SECRET = os.getenv("calender_client_secret")