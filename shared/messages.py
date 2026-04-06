"""
CMPT 371 A3: Shared JSON Message Utilities
Architecture: Newline-delimited JSON over TCP
"""
import json
from shared.constants import BUFFER_SIZE
_socket_buffers = {}

def send_json(conn, payload):
    message = json.dumps(payload) + "\n"
    conn.sendall(message.encode("utf-8"))

def receive_json(conn):
    # Read one newline delimited JSON message from a socket
    # Use socket file descriptor as a key for per-connection buffer state
    key = conn.fileno()
    # Retrieve any previously unread bytes for this socket
    buffer = _socket_buffers.get(key, "")

    while True:
        # If we already have a full message line, parse and return it immediately
        if "\n" in buffer:
            line, buffer = buffer.split("\n", 1)
            # Save any extra bytes after the first newline for the next call
            _socket_buffers[key] = buffer

            # Ignore empty lines
            line = line.strip()
            if not line:
                continue
            try:
                return json.loads(line)
            except json.JSONDecodeError:
                return None

        # No complete line yet, pull more bytes from socket
        data = conn.recv(BUFFER_SIZE)
        if not data:
            _socket_buffers.pop(key, None)
            return None
        # Append newly received text to buffered stream data
        buffer += data.decode("utf-8")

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