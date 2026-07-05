import os
import requests
from dotenv import load_dotenv

load_dotenv()

INSTANCE_ID = os.getenv("GREEN_INSTANCE_ID")
TOKEN = os.getenv("GREEN_TOKEN")
API_URL = os.getenv("GREEN_API_URL")

url = f"{API_URL}/waInstance{INSTANCE_ID}/sendMessage/{TOKEN}"

payload = {
    "chatId": "917906000252@c.us",
    "message": "Hello, this is a test message!"
}

response = requests.post(url, json=payload)

print(response.status_code)
print(response.text)