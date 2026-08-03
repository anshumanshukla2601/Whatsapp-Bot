from flask import Flask, request
from chatbot import chatbot
from whatsapp import whatsapp
from memory import get_or_create_customer, save_chat_message

import requests

app = Flask(__name__)


@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.json
    print("=" * 50) 
    print("Webhook received") 
    print("idMessage:", data.get("idMessage")) 
    print("Timestamp:", data.get("timestamp")) 
    print(data)

    try:
        if data["typeWebhook"] != "incomingMessageReceived":
            return "OK", 200
        message_data = data.get("messageData", {})
        if "textMessageData" not in message_data:
            return "OK", 200

        message = message_data["textMessageData"]["textMessage"]
        sender_data = data["senderData"]
        chat_id = sender_data["chatId"]

        customer_id = get_or_create_customer(
            chat_id=chat_id,
            whatsapp_number=sender_data.get("sender"),
            whatsapp_wid=chat_id,
            sender_name=sender_data.get("senderName"),
        )

        is_new=save_chat_message(
            customer_id=customer_id,
            message_id=data.get("idMessage"),
            message=message,
            sender_type="customer",
            webhook_type=data.get("typeWebhook"),
            message_type=message_data.get("typeMessage"),
            status="received",
            timestamp=data.get("timestamp"),
        )
        if not is_new:
            print("Duplicate webhook ignored")
            return "OK", 200

        reply = chatbot(customer_id, message)

        save_chat_message(
            customer_id=customer_id,
            message_id=f"bot-{data.get('idMessage')}",
            message=reply,
            sender_type="bot",
            webhook_type=data.get("typeWebhook"),
            message_type="text",
            status="sent",
            timestamp=data.get("timestamp"),
        )

        whatsapp.send_message(chat_id, reply)
    except Exception as e:
        print(e)

    return "OK", 200

@app.route("/",methods=["GET"])
def home():
    return "Whatsapp Bot Running", 200


app.run(port=5000, debug=False)