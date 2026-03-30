import json
from shared.constants import BUFFER_SIZE

def send_json(conn, payload):
    message = json.dumps(payload) + "\n"
    conn.sendall(message.encode("utf-8"))

def receive_json(conn):
    data = conn.recv(BUFFER_SIZE).decode("utf-8")

    if not data:
        return None

    for chunk in data.strip().split("\n"):
        if chunk:
            return json.loads(chunk)

    return 

def make_error(message):
    return {
        "type": "ERROR",
        "message": message
    }


def make_welcome(player_label):
    return {
        "type": "WELCOME",
        "payload": player_label
    }


def make_game_over(status):
    return {
        "type": "GAME_OVER",
        "status": status
    }