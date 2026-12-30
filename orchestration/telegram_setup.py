"""Find your Telegram chat ID, then send a test message."""
import os
import sys

import requests
from dotenv import load_dotenv

load_dotenv()
token = os.environ.get("TELEGRAM_BOT_TOKEN")
chat_id = os.environ.get("TELEGRAM_CHAT_ID")
if not token:
    sys.exit("Add TELEGRAM_BOT_TOKEN to .env first")


def call(method, **values):
    try:
        reply = requests.post(f"https://api.telegram.org/bot{token}/{method}",
                              json=values, timeout=30)
    except requests.RequestException as error:
        # Only the type, because the full error would show the token
        sys.exit(f"Could not reach Telegram: {type(error).__name__}")
    if not reply.ok:
        sys.exit(f"Telegram refused: {reply.json().get('description')}")
    return reply.json()["result"]


if not chat_id:
    chats = {update["message"]["chat"]["id"]
             for update in call("getUpdates") if "message" in update}
    if not chats:
        sys.exit("No messages yet. Say hi to your bot, then run this again")
    for found in chats:
        print(f"Add this line to .env:  TELEGRAM_CHAT_ID={found}")
else:
    call("sendMessage", chat_id=chat_id,
         text="Test: fuel procurement alerts are working")
    print("Test message sent. Check Telegram")
