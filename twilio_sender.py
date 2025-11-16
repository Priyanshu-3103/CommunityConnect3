import os
from dotenv import load_dotenv
from twilio.rest import Client

load_dotenv()

ACCOUNT_SID = os.getenv("ACCOUNT_SID")
AUTH_TOKEN = os.getenv("AUTH_TOKEN")
TWILIO_NUMBER = os.getenv("TWILIO_NUMBER")

# If credentials are missing, don't raise at import time — allow the app to run
# and make send_many a no-op (returns 0) so the UI is usable for testing.
if not all([ACCOUNT_SID, AUTH_TOKEN, TWILIO_NUMBER]):
    client = None
else:
    client = Client(ACCOUNT_SID, AUTH_TOKEN)

def send_many(numbers, message):
    # Returns how many were successful (best-effort)
    if not client:
        print("Twilio client not configured; skipping sending messages.")
        return 0

    sent = 0
    for n in numbers:
        try:
            client.messages.create(
                body=message,
                from_=TWILIO_NUMBER,
                to=n
            )
            sent += 1
        except Exception as e:
            print(f"Failed to send to {n}: {e}")
    return sent
