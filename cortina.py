from datetime import datetime

from mqtt_config import HOST, KEEPALIVE, PORT, TOPIC_ALL_COMMANDS, new_client, publish_json, text_payload


STATE = {"abertura": 0}
STATUS_TOPIC = "sala/cortina/status"
COMMAND_TOPIC = "sala/cortina/comando"


def show_status() -> None:
    print(f"[cortina] abertura {STATE['abertura']}%")


def publish_status(client) -> None:
    publish_json(
        client,
        STATUS_TOPIC,
        {
            "item": "cortina",
            "abertura": STATE["abertura"],
            "atualizado_em": datetime.now().strftime("%H:%M:%S"),
        },
    )


def apply_command(client, command: str) -> None:
    command = command.lower()
    if command == "abrir":
        STATE["abertura"] = 100
    elif command == "fechar":
        STATE["abertura"] = 0
    elif command.startswith("abrir "):
        try:
            STATE["abertura"] = max(0, min(100, int(command.split(maxsplit=1)[1])))
        except ValueError:
            print("[cortina] abertura invalida")
            return
    elif command != "status":
        return

    show_status()
    publish_status(client)


def main() -> None:
    client = new_client("item-cortina")

    def on_connect(client, userdata, flags, reason_code, properties):
        print("[cortina] conectada ao broker")
        client.subscribe(COMMAND_TOPIC)
        client.subscribe(TOPIC_ALL_COMMANDS)
        publish_status(client)

    def on_message(client, userdata, message):
        command = text_payload(message)
        print(f"[cortina] comando recebido em {message.topic}: {command}")
        apply_command(client, command)

    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(HOST, PORT, KEEPALIVE)
    client.loop_forever()


if __name__ == "__main__":
    main()
