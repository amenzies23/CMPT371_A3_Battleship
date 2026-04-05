# Entry point for the client, start Tkinter app and connect the client to the server
import random
import socket
import json
import threading

### fix sys.path on different terminal
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from .gui import GameGUI
from shared.constants import (
    HOST,
    PORT,
    BUFFER_SIZE,
    MSG_CONNECT,
    MSG_FIRE,
    MSG_PLACE_SHIPS,
    MSG_WELCOME,
    MSG_PLACE_PHASE,
    MSG_UPDATE,
    MSG_ERROR,
    MSG_GAME_OVER
)
from shared.messages import send_json, receive_json

def send_fire(conn,row,col):
    send_json(conn,{
        "type": MSG_FIRE,
        "row": row,
        "col": col
    })

def send_ship_placement(conn, gui, ships):
    # Send final ship placement list to the server after user confirmation
    send_json(conn, {"type": MSG_PLACE_SHIPS, "ships": ships})
    gui.status_var.set("Ships submitted. Waiting for other player...")


def game_loop(client, gui):
    while True:
        msg = receive_json(client)
        if msg is None:
            gui.root.after(0, gui.status_var.set, "Disconnected")
            break

        msg_type = msg.get("type")

        if msg_type == MSG_PLACE_PHASE:
            # Server instructs the client to begin the ship placement phase
            gui.root.after(
                0,
                gui.enter_placement_mode,
                lambda ships: send_ship_placement(client, gui, ships),
            )

        elif msg_type == MSG_WELCOME:
            gui.root.after(0, gui.set_role, msg.get("payload"))

        elif msg_type == MSG_UPDATE:
            gui.root.after(0, gui.update_boards, msg)

        elif msg_type == MSG_ERROR:
            error_message = msg.get("message", "Unknown error")
            gui.root.after(0, gui.status_var.set, f"Error: {error_message}")

        elif msg_type == MSG_GAME_OVER:
            game_status = msg.get("status", "Game over")
            gui.root.after(0, gui.status_var.set, f"Game over: {game_status}")
            break


def start_client():
    # socket setup
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        # connecting to server
        client.connect((HOST, PORT))
        gui = GameGUI(fire_callback=lambda row, col: send_fire(client, row, col))
        print(f"[CONNECTED] Client connected to {HOST}:{PORT}")

        send_json(client, {"type": MSG_CONNECT})
        print("[SENT] CONNECT handshake sent.")
        thread = threading.Thread(target=game_loop, args=(client, gui), daemon=True)
        thread.start()
        gui.start()


    except socket.error as msg:
        print(msg)
        return
    except json.decoder.JSONDecodeError:
        print(f"[ERROR] invalid JSON format")
        # client.close()
        return

    while True:
        data = client.recv(BUFFER_SIZE).decode("utf-8")


        if not data:
            print(f"[DISCONNECTED] Client disconnected from {HOST}:{PORT}")
            break

        clean_data = receive_json(client)

        try:
            msg = json.loads(clean_data)
        except json.decoder.JSONDecodeError:
            print(f"[ERROR] invalid JSON format")
            #client.close()
            break
        # print(f"[Received] {msg}")


        client.close()
    client.close()

if __name__ == "__main__":
    start_client()
