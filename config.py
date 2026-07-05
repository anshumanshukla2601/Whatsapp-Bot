import os
from dotenv import load_dotenv

load_dotenv()

INSTANCE = os.getenv("GREEN_INSTANCE_ID")
TOKEN = os.getenv("GREEN_TOKEN")
API_URL = os.getenv("GREEN_API_URL")

GEMINI_KEY = os.getenv("GEMINI_API_KEY")