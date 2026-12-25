import os

from dotenv import load_dotenv
from sarvamai import SarvamAI
from sarvamai.play import save

load_dotenv()

client = SarvamAI(api_subscription_key=os.environ["API_KEY"], timeout=90)

try:
    response = client.text_to_speech.convert(
        text="<happy>You came back! [LAUGH] I knew you would.",
        language_code="en-IN",
        model="bulbul:v4-pro",
        speaker="aparna_en_companion",
    )
    save(response, "output.wav")
    print("Saved output.wav")
except Exception as e:
    print(f"Request failed: {e}")
