"""
CMPT 371 A3: Multiplayer Battleship server
Architecture: JSON over TCP protocol
Reference: ChatGPT was used to help adapt our initial server setup to work with the pre-game lobby, adding
adding the functions handle_client, and try_matchmake. This was used to help get ideas, not copy and paste the code
"""
import socket
import threading

from shared.constants import (
    HOST,
    PORT,
    MSG_CONNECT,
    MSG_USER_CHECK,
    MSG_USER_STATUS,
    MSG_USER_CONFIRM,
    MSG_USER_READY,
    MSG_HISTORY_REQ,
    MSG_HISTORY_DATA,
)
from .game import game_session
from shared.messages import send_json, receive_json, make_error
from .database import init_db, user_exists, get_or_create_user, get_user_history, record_match_result

# Temporarily hold connected clients until we form the game session
matchmaking_queue = []
queue_lock = threading.Lock()

def _on_game_end(result_payload):
    # Send the data from one completed game to the database for the users

    record_match_result(
        player_one_username=result_payload["username_p1"],
        player_two_username=result_payload["username_p2"],
        winner_username=result_payload["winner_username"],
        player_one_ships_sunk=result_payload["p1_ships_sunk"],
        player_two_ships_sunk=result_payload["p2_ships_sunk"],
    )

def _try_matchmake():
    # Start a game thread whenever at least 2 queued players are available
    with queue_lock:
        if len(matchmaking_queue) < 2:
            return

        player_one = matchmaking_queue.pop(0)
        player_two = matchmaking_queue.pop(0)

    print("[MATCH] 2 players found. Spawning GameSession thread.")
    threading.Thread(
        target=game_session,
        args=(
            player_one["conn"],
            player_two["conn"],
            player_one["username"],
            player_two["username"],
            _on_game_end,
        ),
        daemon=True,
    ).start()

def _handle_client(conn, addr):
    """
    Handles all the pre-game lobby messages for one connected client

    Database-related responsibilities in this flow:
    - USER_CHECK: verify whether a username already exists
    - USER_CONFIRM: create the user if needed, or reuse the existing account
    - HISTORY_REQ: fetch match history for the authenticated username

    The server does not allow CONNECT until a username has been authenticated,
    which ensures history lookup and match recording are tied to a real account
    """
    print(f"[NEW CONNECTION] {addr} connected.")
    authenticated_username = None

    try:
        while True:
            message = receive_json(conn)
            if message is None:
                conn.close()
                return

            message_type = message.get("type")

            if message_type == MSG_USER_CHECK:
                # Check whether the name is already in the users table
                requested_username = (message.get("username") or "").strip()
                if not requested_username:
                    send_json(conn, make_error("Username cannot be empty."))
                    continue

                send_json(
                    conn,
                    {
                        "type": MSG_USER_STATUS,
                        "username": requested_username,
                        "exists": user_exists(requested_username),
                    },
                )

            elif message_type == MSG_USER_CONFIRM:
                # Confirm the username and create the account if it does not already exist
                requested_username = (message.get("username") or "").strip()
                confirm_existing = bool(message.get("confirm", False))

                if not requested_username:
                    send_json(conn, make_error("Username cannot be empty."))
                    continue

                if not confirm_existing:
                    send_json(conn, make_error("Username not confirmed."))
                    continue

                stored_username, was_created = get_or_create_user(requested_username)
                if not stored_username:
                    send_json(conn, make_error("Invalid username."))
                    continue

                authenticated_username = stored_username
                send_json(
                    conn,
                    {
                        "type": MSG_USER_READY,
                        "username": authenticated_username,
                        "created": was_created,
                    },
                )
            elif message_type == MSG_HISTORY_REQ:
                # Return the stored match history for the user
                if not authenticated_username:
                    send_json(conn, make_error("Authenticate username first."))
                    continue

                records, stats = get_user_history(authenticated_username)
                send_json(
                    conn,
                    {
                        "type": MSG_HISTORY_DATA,
                        "records": records,
                        "stats": stats,
                    },
                )

            elif message_type == MSG_CONNECT:
                # Only authenticated users may enter the matchmaking queue
                # (The word authenticated here just means they have a username, we are not doing any real auth)
                if not authenticated_username:
                    send_json(conn, make_error("Authenticate username first."))
                    continue

                with queue_lock:
                    matchmaking_queue.append({"conn": conn, "username": authenticated_username})
                    print(f"[QUEUE] Player '{authenticated_username}' added. Queue size: {len(matchmaking_queue)}")

                _try_matchmake()
                return # game_session now owns this socket

            else:
                send_json(conn, make_error("Unexpected message type during lobby flow."))

    except Exception as exception:
        print(f"[ERROR] Client flow error from {addr}: {exception}")
        conn.close()

def start_server():
    # Main server listener loop
    init_db()

    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind((HOST, PORT))
    server_socket.listen()

    print(f"[STARTING] Server is listening on {HOST}:{PORT}")

    try:
        while True:
            conn, addr = server_socket.accept()
            threading.Thread(target=_handle_client, args=(conn, addr), daemon=True).start()

    except KeyboardInterrupt:
        print("\n[SHUTDOWN] Server closing...")

    finally:
        server_socket.close()


if __name__ == "__main__":
    start_server()