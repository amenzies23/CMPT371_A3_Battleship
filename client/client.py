# Entry point for the client, start Tkinter app and connect the client to the server
"""
CMPT 371 A3: Multiplayer Battleship client side
Architecture: JSON over TCP protocol with Tkinter lobby and game interfaces
Reference: ChatGPT was used to help refine/debug the client control flow so that the pre-game lobby,
username validation, confirmation, history requests, queue connection could work correctly with the server protocol.

This was used to help get ideas and explanations, not to copy and paste the code.
"""

import socket
import json
import threading

from .gui import GameGUI, LobbyGUI
from shared.constants import (
    HOST,
    PORT,
    MSG_CONNECT,
    MSG_FIRE,
    MSG_PLACE_SHIPS,
    MSG_WELCOME,
    MSG_PLACE_PHASE,
    MSG_UPDATE,
    MSG_ERROR,
    MSG_GAME_OVER,
    MSG_USER_CHECK,
    MSG_USER_STATUS,
    MSG_USER_CONFIRM,
    MSG_USER_READY,
    MSG_HISTORY_REQ,
    MSG_HISTORY_DATA,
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

def check_username_exists(connection_socket, username):
    send_json(connection_socket, {"type": MSG_USER_CHECK, "username": username})
    response = receive_json(connection_socket)
    if response is None:
        raise RuntimeError("Server disconnected.")
    if response.get("type") == MSG_ERROR:
        raise RuntimeError(response.get("message", "Unknown error"))
    if response.get("type") != MSG_USER_STATUS:
        raise RuntimeError("Unexpected response while checking username.")
    return bool(response.get("exists"))

def confirm_username(connection_socket, username, confirm_existing=True):
    send_json(
        connection_socket,
        {"type": MSG_USER_CONFIRM, "username": username, "confirm": confirm_existing},
    )
    response = receive_json(connection_socket)
    if response is None:
        raise RuntimeError("Server disconnected.")
    if response.get("type") == MSG_ERROR:
        raise RuntimeError(response.get("message", "Unknown error"))
    if response.get("type") != MSG_USER_READY:
        raise RuntimeError("Unexpected response while confirming username.")
    return response.get("username"), bool(response.get("created"))

def fetch_history(connection_socket):
    send_json(connection_socket, {"type": MSG_HISTORY_REQ})
    response = receive_json(connection_socket)
    if response is None:
        raise RuntimeError("Server disconnected.")
    if response.get("type") == MSG_ERROR:
        raise RuntimeError(response.get("message", "Unknown error"))
    if response.get("type") != MSG_HISTORY_DATA:
        raise RuntimeError("Unexpected response while loading history.")
    return response

def connect_to_queue(connection_socket):
    send_json(connection_socket, {"type": MSG_CONNECT})

def game_loop(client, gui):
    while True:
        msg = receive_json(client)
        if msg is None:
            gui.root.after(0, gui.status_var.set, "Disconnected")
            gui.root.after(0, gui.root.destroy)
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
            gui.root.after(0, gui.on_game_over, game_status)
            break


def start_client():
  while True:
        # socket setup
        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            # Connect to server
            client.connect((HOST, PORT))
            print(f"[CONNECTED] Client connected to {HOST}:{PORT}")

            # Show lobby UI, passing GUI callbacks that wrap TCP request/response helpers. The lobby will use these to 
            # ask the server whether a username exists, confirm it, fetch history, and send the CONNECT message that joins matchmaking
            lobby = LobbyGUI(
                check_user_callback=lambda username: check_username_exists(client, username),
                confirm_user_callback=lambda username, confirm: confirm_username(client, username, confirm),
                fetch_history_callback=lambda: fetch_history(client),
                connect_callback=lambda: connect_to_queue(client),
            )

            should_start_game = lobby.start()
            if not should_start_game:
                client.close()
                return

            print("[SENT] CONNECT request sent.")
            
            # Create game GUI and start game loop in background thread
            gui = GameGUI(fire_callback=lambda row, col: send_fire(client, row, col))
            thread = threading.Thread(target=game_loop, args=(client, gui), daemon=True)
            thread.start()

            # Block until game ends and user chooses action
            action = gui.start()
            client.close()

            # Handle post-game choice
            if action == "menu":
                # Loop back to lobby with fresh connection
                continue
            else:
                # Exit application
                return
            
        except socket.error as msg:
            print(f"[ERROR] {msg}")
            client.close()
            return
        except json.decoder.JSONDecodeError:
            print("[ERROR] Invalid JSON format")
            client.close()
            return

if __name__ == "__main__":
    start_client()
