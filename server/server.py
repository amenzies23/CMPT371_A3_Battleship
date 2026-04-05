import socket
import threading
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from shared.constants import (
    HOST,
    PORT,
    BUFFER_SIZE,
    MSG_CONNECT,
)
from .game import game_session

# Temporarily hold connected clients until we form the game session
matchmaking_queue = []

def start_server():
    # Main server event loop
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    server.bind((HOST, PORT))
    server.listen()

    print(f"[STARTING] Server is listening on {HOST}:{PORT}")

    try: 
        while True:
            # Block until a new client connects
            conn, addr = server.accept()
            print(f"[NEW CONNECTION] {addr} connected.")

            # Receive the initial handshake packet
            data = conn.recv(BUFFER_SIZE).decode("utf-8")
            if not data:
                conn.close()
                continue

            # If multiple messages arrive together in the TCP stream, 
            # we only inspect the first message using the newline boundary
            clean_data = data.strip().split("\n")[0]

            try:
                msg = json.loads(clean_data)
            except json.JSONDecodeError:
                print("[ERROR] Received invalid JSON during handshake.")
                conn.close()
                continue

            # Protocol: check for the initial CONNECT handshake.
            if msg.get("type") == MSG_CONNECT:
                matchmaking_queue.append(conn)
                print(f"[QUEUE] Player added. Queue size: {len(matchmaking_queue)}")

                # Session Management: when 2 players are queued, match them up
                if len(matchmaking_queue) >= 2:
                    player_1 = matchmaking_queue.pop(0)
                    player_2 = matchmaking_queue.pop(0)

                    # Spawn an isolated GameSession thread for the matched pair.
                    print("[MATCH] 2 players found. Spawning GameSession thread.")
                    threading.Thread(
                        target=game_session,
                        args=(player_1, player_2),
                        daemon=True,
                    ).start()
            else:
                print("[ERROR] Expected CONNECT handshake. Closing socket.")
                conn.close()

    except KeyboardInterrupt:
        print("\n[SHUTDOWN] Server closing...")

    finally:
        server.close()


if __name__ == "__main__":
    start_server()