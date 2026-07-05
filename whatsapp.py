import requests
import time
from config import *

class WhatsApp:
    def __init__(self):
        self.base_url = f"{API_URL}/waInstance{INSTANCE}"

    def send_typing(self, chat_id):
        url = f"{self.base_url}/sendChatState/{TOKEN}"
        payload = {
            "chatId": chat_id,
            "chatState": "typing"
        }

        try:
            requests.post(url, json=payload,timeout=10)
        except Exception as e:
            print("Typing Error:", e)


    def send_message(self,chat_id, message):
        url = f"{self.base_url}/sendMessage/{TOKEN}"
        payload = {
            "chatId": chat_id,
            "message": message
        }
        try:
            self.send_typing(chat_id)
            time.sleep(min(len(message) / 20, 3))
            response = requests.post(url, json=payload,timeout=10)

            if response.status_code == 200:
                print("Message Sent")
                print(response.json())
                return response.json()
            else:
                print("Failed")
                print(response.text)
                return False
            
        except Exception as e:
            print("Send Error:",e)
            return False
        
    def check_whatsapp(self,phone_number):
        url = f"{self.base_url}/checkWhatsapp/{TOKEN}"
        payload = {
            "phoneNumber": phone_number
        }
        try:
            response = requests.post(url, json=payload,timeout=10)
            return response.json()
            
        except Exception as e:
            print("Check Error:",e)
            return response.json()
        

    @staticmethod
    def format_chat_id(phone):
        phone = phone.replace("+", "").replace("-", "").replace(" ", "")

        if not phone.endswith("@c.us"):
            phone += "@c.us"

        return phone
    

whatsapp = WhatsApp()