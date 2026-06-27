import random
import time
from datetime import datetime

from mqtt_config import HOST, KEEPALIVE, PORT, new_client, publish_json, text_payload


STATE = {"presenca": False, "auto": True}


def publish_status(client) -> None:
    publish_json(
        client,
        "sala/sensores/presenca",
        {
            "item": "sensor_presenca",
            "presenca": STATE["presenca"],
            "modo": "auto" if STATE["auto"] else "manual",
            "atualizado_em": datetime.now().strftime("%H:%M:%S"),
        },
    )
    print(f"[presenca] {'movimento detectado' if STATE['presenca'] else 'sem movimento'}")


def apply_command(client, command: str) -> None:
    command = command.lower()
    if command == "entrar":
        STATE["auto"] = False
        STATE["presenca"] = True
    elif command == "sair":
        STATE["auto"] = False
        STATE["presenca"] = False
    elif command == "auto":
        STATE["auto"] = True
    else:
        return
    publish_status(client)


def main() -> None:
    client = new_client("item-sensor-presenca")

    def on_connect(client, userdata, flags, reason_code, properties):
        print("[presenca] conectado ao broker")
        client.subscribe("sala/presenca/comando")
        publish_status(client)

    def on_message(client, userdata, message):
        command = text_payload(message)
        print(f"[presenca] comando recebido: {command}")
        apply_command(client, command)

    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(HOST, PORT, KEEPALIVE)
    client.loop_start()

    try:
        while True:
            if STATE["auto"] and random.random() < 0.35:
                STATE["presenca"] = not STATE["presenca"]
                publish_status(client)
            time.sleep(5)
    except KeyboardInterrupt:
        print("\n[presenca] encerrando")
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
