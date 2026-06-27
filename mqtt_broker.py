import socket
import threading
from dataclasses import dataclass, field

from mqtt_config import HOST, PORT


PACKET_CONNECT = 1
PACKET_CONNACK = 2
PACKET_PUBLISH = 3
PACKET_SUBSCRIBE = 8
PACKET_SUBACK = 9
PACKET_PINGREQ = 12
PACKET_PINGRESP = 13
PACKET_DISCONNECT = 14


@dataclass
class Session:
    sock: socket.socket
    address: tuple[str, int]
    client_id: str = "desconhecido"
    subscriptions: set[str] = field(default_factory=set)


sessions: list[Session] = []
retained_messages: dict[str, bytes] = {}
lock = threading.Lock()


def encode_remaining_length(length: int) -> bytes:
    encoded = bytearray()
    while True:
        digit = length % 128
        length //= 128
        if length > 0:
            digit |= 0x80
        encoded.append(digit)
        if length == 0:
            return bytes(encoded)


def read_exact(sock: socket.socket, size: int) -> bytes | None:
    data = bytearray()
    while len(data) < size:
        chunk = sock.recv(size - len(data))
        if not chunk:
            return None
        data.extend(chunk)
    return bytes(data)


def read_packet(sock: socket.socket) -> tuple[int, int, bytes] | None:
    first = read_exact(sock, 1)
    if not first:
        return None

    multiplier = 1
    remaining_length = 0
    while True:
        encoded_byte = read_exact(sock, 1)
        if not encoded_byte:
            return None
        value = encoded_byte[0]
        remaining_length += (value & 127) * multiplier
        if (value & 128) == 0:
            break
        multiplier *= 128

    payload = read_exact(sock, remaining_length)
    if payload is None:
        return None
    return first[0] >> 4, first[0] & 0x0F, payload


def read_utf(buffer: bytes, index: int) -> tuple[str, int]:
    size = int.from_bytes(buffer[index : index + 2], "big")
    index += 2
    value = buffer[index : index + size].decode("utf-8", errors="replace")
    return value, index + size


def packet_publish(topic: str, payload: bytes, *, retain: bool = False) -> bytes:
    topic_bytes = topic.encode("utf-8")
    variable_header = len(topic_bytes).to_bytes(2, "big") + topic_bytes
    body = variable_header + payload
    flags = 0x01 if retain else 0x00
    return bytes([(PACKET_PUBLISH << 4) | flags]) + encode_remaining_length(len(body)) + body


def topic_matches(filter_topic: str, topic: str) -> bool:
    filter_parts = filter_topic.split("/")
    topic_parts = topic.split("/")

    for index, filter_part in enumerate(filter_parts):
        if filter_part == "#":
            return index == len(filter_parts) - 1
        if index >= len(topic_parts):
            return False
        if filter_part != "+" and filter_part != topic_parts[index]:
            return False

    return len(topic_parts) == len(filter_parts)


def safe_send(session: Session, data: bytes) -> bool:
    try:
        session.sock.sendall(data)
        return True
    except OSError:
        return False


def deliver(topic: str, payload: bytes, *, retain: bool) -> None:
    with lock:
        if retain:
            retained_messages[topic] = payload
        targets = [
            session
            for session in sessions
            if any(topic_matches(subscription, topic) for subscription in session.subscriptions)
        ]

    packet = packet_publish(topic, payload, retain=retain)
    dead_sessions: list[Session] = []
    for target in targets:
        if not safe_send(target, packet):
            dead_sessions.append(target)

    if dead_sessions:
        with lock:
            for session in dead_sessions:
                if session in sessions:
                    sessions.remove(session)


def send_retained_messages(session: Session, subscription: str) -> None:
    with lock:
        items = list(retained_messages.items())
    for topic, payload in items:
        if topic_matches(subscription, topic):
            safe_send(session, packet_publish(topic, payload, retain=True))


def handle_connect(session: Session, payload: bytes) -> None:
    index = 0
    protocol_name, index = read_utf(payload, index)
    index += 4
    client_id, _ = read_utf(payload, index)
    session.client_id = client_id or f"{session.address[0]}:{session.address[1]}"
    session.sock.sendall(bytes([PACKET_CONNACK << 4, 2, 0, 0]))
    print(f"[broker] conectado: {session.client_id} ({protocol_name})")


def handle_subscribe(session: Session, payload: bytes) -> None:
    packet_id = payload[0:2]
    index = 2
    qos_grants = bytearray()
    new_subscriptions: list[str] = []

    while index < len(payload):
        topic_filter, index = read_utf(payload, index)
        index += 1
        session.subscriptions.add(topic_filter)
        qos_grants.append(0)
        new_subscriptions.append(topic_filter)

    response = bytes([PACKET_SUBACK << 4]) + encode_remaining_length(2 + len(qos_grants)) + packet_id + qos_grants
    session.sock.sendall(response)

    for subscription in new_subscriptions:
        print(f"[broker] {session.client_id} assinou {subscription}")
        send_retained_messages(session, subscription)


def handle_publish(flags: int, payload: bytes) -> None:
    topic, index = read_utf(payload, 0)
    message_payload = payload[index:]
    retain = bool(flags & 0x01)
    text = message_payload.decode("utf-8", errors="replace")
    print(f"[broker] publish {topic}: {text}")
    deliver(topic, message_payload, retain=retain)


def handle_client(sock: socket.socket, address: tuple[str, int]) -> None:
    session = Session(sock=sock, address=address)
    with lock:
        sessions.append(session)

    try:
        while True:
            packet = read_packet(sock)
            if packet is None:
                break

            packet_type, flags, payload = packet
            if packet_type == PACKET_CONNECT:
                handle_connect(session, payload)
            elif packet_type == PACKET_SUBSCRIBE:
                handle_subscribe(session, payload)
            elif packet_type == PACKET_PUBLISH:
                handle_publish(flags, payload)
            elif packet_type == PACKET_PINGREQ:
                sock.sendall(bytes([PACKET_PINGRESP << 4, 0]))
            elif packet_type == PACKET_DISCONNECT:
                break
    except OSError as exc:
        print(f"[broker] cliente caiu: {session.client_id} ({exc})")
    finally:
        with lock:
            if session in sessions:
                sessions.remove(session)
        try:
            sock.close()
        except OSError:
            pass
        print(f"[broker] desconectado: {session.client_id}")


def main() -> None:
    print("[broker] MQTT local em Python")
    print(f"[broker] aguardando conexoes em {HOST}:{PORT}")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((HOST, PORT))
        server.listen()
        while True:
            client_sock, address = server.accept()
            thread = threading.Thread(target=handle_client, args=(client_sock, address), daemon=True)
            thread.start()


if __name__ == "__main__":
    main()
