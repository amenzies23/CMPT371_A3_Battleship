# Entry point for the client, start Tkinter app and connect the client to the server
import random
import socket
import json
import threading


import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))



from gui import GameGUI
from shared.constants import (
    HOST,
    PORT,
    BUFFER_SIZE,
    MSG_CONNECT,
    MSG_FIRE,
    MSG_PLACE_SHIPS,
    SHIP_SIZES,
    BOARD_SIZE,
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


def generate_random_ships():
    ships = []
    used = set()
    for length in SHIP_SIZES:
        placed = False

        while not placed:
            #randomly pick (x,y) from the board.
            row = random.randint(0, BOARD_SIZE - 1)
            col = random.randint(0, BOARD_SIZE - 1)
            direction = random.choice(["H", "V"])

            # Boundary check
            if direction == "H" and col + length > BOARD_SIZE:
                continue
            if direction == "V" and row + length > BOARD_SIZE:
                continue

            # Build all cells this ship would occupy
            ship_coords = []
            for i in range(length):
                curr_row = row + (i if direction == "V" else 0)
                curr_col = col + (i if direction == "H" else 0)
                ship_coords.append((curr_row, curr_col))

            # Overlap check
            if any(coord in used for coord in ship_coords):
                continue

            # Mark cells as used
            for coord in ship_coords:
                used.add(coord)

            # Save ship in the exact format game.py expects
            ships.append({
                "row": row,
                "col": col,
                "length": length,
                "direction": direction
            })

            placed = True

    return ships
def game_loop(client, gui):
    while True:

        #         print(f"[PLACED] {len(ships)} ships sent.")
        #
        #     elif type == MSG_FIRE:
        #         send_json(client, {"type": MSG_FIRE})
        #     elif type == MSG_UPDATE:
        #         print(f"[UPDATED] {msg.get('type')}")
        #
        #     elif type == MSG_ERROR:
        #         print("[ERROR]", msg.get("message"))
        #
        #     elif type == MSG_GAME_OVER:
        #         print("[GAME OVER]", msg.get("status"))
        #         break

        msg = receive_json(client)
        if msg is None:
            print("[ERROR] Client disconnected.")
            gui.root.after(0, gui.status_var.set, "Disconnected")
            break

        msg_type = msg.get("type")
        # print(f"[RECEIVED] {msg_type}")
        if msg_type == MSG_PLACE_PHASE:
            gui.root.after(0, gui.set_place_phase, True)

            ships = generate_random_ships()
            send_json(client, {
                "type": MSG_PLACE_SHIPS,
                "ships": ships
            })
            print(f"[PLACED] {len(ships)} ships sent.")
            gui.root.after(0, gui.set_place_phase, False)
            # gui.root.after(0, gui.status_var.set, "Ships placed. Waiting...")

        elif msg_type == MSG_UPDATE:
            gui.root.after(0, gui.update_boards, msg)

        elif msg_type == MSG_ERROR:
            error_message = msg.get("message", "Unknown error")
            print("[ERROR]", error_message)
            gui.root.after(0, gui.status_var.set, f"Error: {error_message}")

        elif msg_type == MSG_GAME_OVER:
            game_status = msg.get("status", "Game over")
            print("[GAME OVER]", game_status)
            gui.root.after(0, gui.status_var.set, f"Game over: {game_status}")
            break


def start_client():
    # placement = False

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

        while True:
            msg = receive_json(client)
            if msg is None:
                print("[ERROR] Client disconnected.")
                break
            print(f"[RECEIVED] {msg.get("type")}") #debug

            type = msg.get("type")
            if type == MSG_PLACE_PHASE:
                ships = generate_random_ships()
                send_json(client,{
                  "type": MSG_PLACE_SHIPS,
                  "ships": ships
                })

                print(f"[PLACED] {len(ships)} ships sent.")

            elif type == MSG_FIRE:
                send_json(client,{"type": MSG_FIRE})
            elif type == MSG_UPDATE:
                print(f"[UPDATED] {msg.get('type')}")

            elif type == MSG_ERROR:
                print("[ERROR]", msg.get("message"))

            elif type == MSG_GAME_OVER:
                print("[GAME OVER]", msg.get("status"))
                break


    except socket.error as msg:
        print(msg)
        return
    except json.decoder.JSONDecodeError:
        print(f"[ERROR] invalid JSON format")
        # client.close()
        return


    # ship placement phrase

    # while placement is False:
    #     data = receive_json(client)
    #     if data is None:
    #         print("[ERROR] Client disconnected.")
    #     if data.get("type") != MSG_PLACE_SHIPS:
    #         print(f"[ERROR] unexpected data received from {HOST}:{PORT}: {data}")
    #     break
    # else:
    #     ships = generate_random_ships()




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
