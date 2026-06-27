import random
import time
from datetime import datetime

from mqtt_config import HOST, KEEPALIVE, PORT, new_client, payload_json, publish_json


STATE = {
    "temperatura": 27.0,
    "umidade": 56.0,
    "ar_ligado": False,
    "temperatura_alvo": 23,
}


def publish_reading(client) -> None:
    drift = random.uniform(-0.15, 0.2)
    if STATE["ar_ligado"] and STATE["temperatura"] > STATE["temperatura_alvo"]:
        drift -= 0.35
    elif not STATE["ar_ligado"]:
        drift += 0.08

    STATE["temperatura"] = max(15.0, min(35.0, STATE["temperatura"] + drift))
    STATE["umidade"] = max(35.0, min(75.0, STATE["umidade"] + random.uniform(-1.0, 1.0)))

    data = {
        "item": "sensor_temperatura",
        "temperatura": round(STATE["temperatura"], 1),
        "umidade": round(STATE["umidade"], 1),
        "atualizado_em": datetime.now().strftime("%H:%M:%S"),
    }
    publish_json(client, "sala/sensores/temperatura", data)
    print(f"[temperatura] {data['temperatura']} C, {data['umidade']}% umidade")


def main() -> None:
    client = new_client("item-sensor-temperatura")

    def on_connect(client, userdata, flags, reason_code, properties):
        print("[temperatura] conectado ao broker")
        client.subscribe("sala/ar/status")

    def on_message(client, userdata, message):
        status = payload_json(message)
        if status:
            STATE["ar_ligado"] = bool(status.get("ligado", False))
            STATE["temperatura_alvo"] = int(status.get("temperatura_alvo", STATE["temperatura_alvo"]))
            print(
                "[temperatura] ar condicionado: "
                f"{'ligado' if STATE['ar_ligado'] else 'desligado'}, "
                f"alvo {STATE['temperatura_alvo']} C"
            )

    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(HOST, PORT, KEEPALIVE)
    client.loop_start()

    try:
        while True:
            publish_reading(client)
            time.sleep(4)
    except KeyboardInterrupt:
        print("\n[temperatura] encerrando")
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
