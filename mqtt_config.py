import json
from typing import Any

import paho.mqtt.client as mqtt


HOST = "127.0.0.1"
PORT = 1884
KEEPALIVE = 30

TOPIC_ALL_COMMANDS = "sala/todos/comando"


def new_client(client_id: str) -> mqtt.Client:
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=client_id,
        protocol=mqtt.MQTTv311,
    )
    return client


def payload_json(message: mqtt.MQTTMessage) -> dict[str, Any]:
    try:
        value = json.loads(message.payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def text_payload(message: mqtt.MQTTMessage) -> str:
    try:
        return message.payload.decode("utf-8").strip()
    except UnicodeDecodeError:
        return ""


def publish_json(
    client: mqtt.Client,
    topic: str,
    data: dict[str, Any],
    *,
    retain: bool = True,
) -> None:
    client.publish(topic, json.dumps(data, ensure_ascii=False), qos=0, retain=retain)
