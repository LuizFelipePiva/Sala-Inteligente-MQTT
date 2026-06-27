import json
import time

from mqtt_config import HOST, KEEPALIVE, PORT, new_client


COMMANDS = {
    "1": ("sala/lampada/comando", "ligar"),
    "2": ("sala/lampada/comando", "desligar"),
    "3": ("sala/lampada/comando", "alternar"),
    "4": ("sala/ar/comando", "ligar"),
    "5": ("sala/ar/comando", "desligar"),
    "6": ("sala/cortina/comando", "abrir"),
    "7": ("sala/cortina/comando", "fechar"),
    "8": ("sala/presenca/comando", "entrar"),
    "9": ("sala/presenca/comando", "sair"),
    "10": ("sala/presenca/comando", "auto"),
}


def print_menu() -> None:
    print()
    print("=== PAINEL DA SALA INTELIGENTE ===")
    print("1  - ligar lampada")
    print("2  - desligar lampada")
    print("3  - alternar lampada")
    print("4  - ligar ar condicionado")
    print("5  - desligar ar condicionado")
    print("6  - abrir cortina")
    print("7  - fechar cortina")
    print("8  - simular pessoa entrando")
    print("9  - simular sala vazia")
    print("10 - sensor de presenca automatico")
    print("11 - definir brilho da lampada")
    print("12 - definir temperatura do ar")
    print("13 - definir abertura da cortina")
    print("14 - rotina cinema")
    print("15 - rotina sair de casa")
    print("0  - sair")


def publish(client, topic: str, payload: str) -> None:
    client.publish(topic, payload, qos=0, retain=False)
    print(f"[painel] enviado {topic}: {payload}")


def run_routine(client, name: str) -> None:
    if name == "cinema":
        steps = [
            ("sala/lampada/comando", "brilho 25"),
            ("sala/cortina/comando", "fechar"),
            ("sala/ar/comando", "temp 22"),
        ]
    else:
        steps = [
            ("sala/lampada/comando", "desligar"),
            ("sala/cortina/comando", "fechar"),
            ("sala/ar/comando", "desligar"),
            ("sala/presenca/comando", "sair"),
        ]

    print(f"[painel] executando rotina: {name}")
    for topic, payload in steps:
        publish(client, topic, payload)
        time.sleep(0.3)


def main() -> None:
    client = new_client("painel-controle")

    def on_connect(client, userdata, flags, reason_code, properties):
        print("[painel] conectado ao broker")
        client.subscribe("sala/#")

    def on_message(client, userdata, message):
        payload = message.payload.decode("utf-8", errors="replace")
        try:
            formatted = json.dumps(json.loads(payload), ensure_ascii=False)
        except json.JSONDecodeError:
            formatted = payload
        print(f"\n[painel] {message.topic} -> {formatted}")

    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(HOST, PORT, KEEPALIVE)
    client.loop_start()

    try:
        while True:
            print_menu()
            option = input("Escolha: ").strip()
            if option == "0":
                break
            if option in COMMANDS:
                topic, payload = COMMANDS[option]
                publish(client, topic, payload)
            elif option == "11":
                value = input("Brilho 0-100: ").strip()
                publish(client, "sala/lampada/comando", f"brilho {value}")
            elif option == "12":
                value = input("Temperatura 16-30 C: ").strip()
                publish(client, "sala/ar/comando", f"temp {value}")
            elif option == "13":
                value = input("Abertura 0-100: ").strip()
                publish(client, "sala/cortina/comando", f"abrir {value}")
            elif option == "14":
                run_routine(client, "cinema")
            elif option == "15":
                run_routine(client, "sair")
            else:
                print("[painel] opcao invalida")
    except KeyboardInterrupt:
        print("\n[painel] encerrando")
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
