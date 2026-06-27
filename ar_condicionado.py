from datetime import datetime

from mqtt_config import HOST, KEEPALIVE, PORT, TOPIC_ALL_COMMANDS, new_client, publish_json, text_payload


STATE = {"ligado": False, "temperatura_alvo": 23, "modo": "frio"}
STATUS_TOPIC = "sala/ar/status"
COMMAND_TOPIC = "sala/ar/comando"


def show_status() -> None:
    modo = "ligado" if STATE["ligado"] else "desligado"
    print(f"[ar] {modo}, alvo {STATE['temperatura_alvo']} C, modo {STATE['modo']}")


def publish_status(client) -> None:
    publish_json(
        client,
        STATUS_TOPIC,
        {
            "item": "ar_condicionado",
            "ligado": STATE["ligado"],
            "temperatura_alvo": STATE["temperatura_alvo"],
            "modo": STATE["modo"],
            "atualizado_em": datetime.now().strftime("%H:%M:%S"),
        },
    )


def apply_command(client, command: str) -> None:
    command = command.lower()
    if command in {"ligar", "on"}:
        STATE["ligado"] = True
    elif command in {"desligar", "off"}:
        STATE["ligado"] = False
    elif command.startswith("temp "):
        try:
            STATE["temperatura_alvo"] = max(16, min(30, int(command.split(maxsplit=1)[1])))
            STATE["ligado"] = True
        except ValueError:
            print("[ar] temperatura invalida")
            return
    elif command.startswith("modo "):
        modo = command.split(maxsplit=1)[1]
        if modo in {"frio", "quente", "ventilar", "auto"}:
            STATE["modo"] = modo
        else:
            print("[ar] modo invalido")
            return
    elif command != "status":
        return

    show_status()
    publish_status(client)


def main() -> None:
    client = new_client("item-ar-condicionado")

    def on_connect(client, userdata, flags, reason_code, properties):
        print("[ar] conectado ao broker")
        client.subscribe(COMMAND_TOPIC)
        client.subscribe(TOPIC_ALL_COMMANDS)
        publish_status(client)

    def on_message(client, userdata, message):
        command = text_payload(message)
        print(f"[ar] comando recebido em {message.topic}: {command}")
        apply_command(client, command)

    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(HOST, PORT, KEEPALIVE)
    client.loop_forever()


if __name__ == "__main__":
    main()
