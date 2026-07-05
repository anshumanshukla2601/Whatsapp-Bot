from flask import Flask, request
from chatbot import chatbot
from whatsapp import whatsapp

import requests

app = Flask(__name__)


@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.json
    print(data)

    try:
        if data["typeWebhook"] != "incomingMessageReceived":
            return "OK", 200
        message_data = data.get("messageData", {})
        if "textMessageData" not in message_data:
            return "OK", 200
        message = message_data["textMessageData"]["textMessage"]
        chat_id = data["senderData"]["chatId"]
        reply = chatbot(message)
        whatsapp.send_message(chat_id, reply)
    except Exception as e:
        print(e)

    return "OK", 200

@app.route("/",methods=["GET"])
def home():
    return "Whatsapp Bot Running", 200


app.run(port=5000, debug=False)