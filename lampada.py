from datetime import datetime

from mqtt_config import HOST, KEEPALIVE, PORT, TOPIC_ALL_COMMANDS, new_client, publish_json, text_payload


STATE = {"ligada": False, "brilho": 80}
STATUS_TOPIC = "sala/lampada/status"
COMMAND_TOPIC = "sala/lampada/comando"


def show_status() -> None:
    modo = "acesa" if STATE["ligada"] else "apagada"
    print(f"[lampada] {modo}, brilho {STATE['brilho']}%")


def publish_status(client) -> None:
    publish_json(
        client,
        STATUS_TOPIC,
        {
            "item": "lampada",
            "ligada": STATE["ligada"],
            "brilho": STATE["brilho"],
            "atualizado_em": datetime.now().strftime("%H:%M:%S"),
        },
    )


def apply_command(client, command: str) -> None:
    command = command.lower()
    if command in {"ligar", "on"}:
        STATE["ligada"] = True
    elif command in {"desligar", "off"}:
        STATE["ligada"] = False
    elif command == "alternar":
        STATE["ligada"] = not STATE["ligada"]
    elif command.startswith("brilho "):
        try:
            STATE["brilho"] = max(0, min(100, int(command.split(maxsplit=1)[1])))
            STATE["ligada"] = STATE["brilho"] > 0
        except ValueError:
            print("[lampada] comando de brilho invalido")
            return
    elif command != "status":
        return

    show_status()
    publish_status(client)


def main() -> None:
    client = new_client("item-lampada")

    def on_connect(client, userdata, flags, reason_code, properties):
        print("[lampada] conectada ao broker")
        client.subscribe(COMMAND_TOPIC)
        client.subscribe(TOPIC_ALL_COMMANDS)
        publish_status(client)

    def on_message(client, userdata, message):
        command = text_payload(message)
        print(f"[lampada] comando recebido em {message.topic}: {command}")
        apply_command(client, command)

    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(HOST, PORT, KEEPALIVE)
    client.loop_forever()


if __name__ == "__main__":
    main()
