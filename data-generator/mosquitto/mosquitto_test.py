import os
import time
import paho.mqtt.client as mqtt
from pathlib import Path
from dotenv import load_dotenv

FILE_DIR = Path(__file__).resolve().parent
BASE_DIR = FILE_DIR.resolve().parent

# Load environment variables
load_dotenv(BASE_DIR / ".env")

BROKER_HOST = "localhost"
BROKER_PORT = 1883
USERNAME = os.getenv('MOSQUITTO_USER')
PASSWORD = os.getenv('MOSQUITTO_PASSWORD')
TOPIC = "test/topic"

def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print("Connected to MQTT broker")
        client.subscribe(TOPIC)
    else:
        print(f"Connection failed with reason code {reason_code}")

def on_message(client, userdata, msg):
    print(f"Received: {msg.payload.decode()} on topic {msg.topic}")

def on_disconnect(client, userdata, reason_code, properties, rc):
    print(f"Disconnected (reason_code={reason_code})")


client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2)
if USERNAME and PASSWORD:
    client.username_pw_set(USERNAME, PASSWORD)

client.on_connect = on_connect
client.on_message = on_message
client.on_disconnect = on_disconnect

print("Connecting...")
client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)

client.loop_start()
time.sleep(1)

print("Publishing test message...")
client.publish(TOPIC, "Hello from Python MQTT client", qos=1)

time.sleep(2)

client.loop_stop()
client.disconnect()