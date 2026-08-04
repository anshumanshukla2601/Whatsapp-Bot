from flask import Flask, request
from chatbot import chatbot
from whatsapp import whatsapp
from customers import (add_customer,update_last_seen)

from history import save_message

import requests

app = Flask(__name__)


@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.json
    print(data)

    try:
        webhook_type = data.get("typeWebhook")
        if data["typeWebhook"] != "incomingMessageReceived":
            return "OK", 200
        message_data = data.get("messageData", {})
        if "textMessageData" not in message_data:
            return "OK", 200
        
        sender = data["senderData"]
        chat_id = sender["chatId"]
        whatsapp_wid = sender["sender"]
        sender_name = sender.get("senderName")
        contact_name = sender.get("senderContactName")
        message = message_data["textMessageData"]["textMessage"]
        message_id = data["idMessage"]
        timestamp = data.get("timestamp")

        add_customer(chat_id=chat_id,sender=whatsapp_wid,sender_name=sender_name,contact_name=contact_name)
        update_last_seen(chat_id)

        save_message(message_id=message_id,chat_id=chat_id,webhook_type=webhook_type,sender_type="customer",message_type="text",message=message,status="received",timestamp=timestamp)


        reply = chatbot(chat_id,message)
        sent = whatsapp.send_message(chat_id, reply)
        if sent:
            bot_message_id = f"BOT_{message_id}"
            save_message(
                message_id=bot_message_id,
                chat_id=chat_id,
                webhook_type="outgoingAPIMessage",
                sender_type="bot",
                message_type="text",
                message=reply,
                status="sent",
                timestamp=timestamp
            )
    except Exception as e:
        print(e)

    return "OK", 200

@app.route("/",methods=["GET"])
def home():
    return "Whatsapp Bot Running", 200


app.run(port=5000, debug=False)