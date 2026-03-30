import threading
from shared.constants import (
    BOARD_SIZE,
    SHIP_SIZES,
    EMPTY,
    SHIP,
    HIT,
    MISS,
    PLAYER_1,
    PLAYER_2,
    MSG_UPDATE,
    MSG_FIRE,
    MSG_PLACE_SHIPS,
    MSG_PLACE_PHASE
)

from shared.messages import (
    send_json,
    receive_json,
    make_error,
    make_game_over,
    make_welcome
)

def make_empty_board():
    return [[EMPTY for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]

def place_ship(board, start_row, start_col, length, direction):
    if direction == "H":
        for c in range(start_col, start_col + length):
            board[start_row][c] = SHIP
    elif direction == "V":
        for r in range(start_row, start_row + length):
            board[r][start_col] = SHIP

def count_remaining_ship_cells(board):
    count = 0
    for row in board:
        for cell in row:
            if cell == SHIP:
                count += 1
    return count

def apply_shot(board, row, col):
    if not (0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE):
        return "invalid"
    
    if board[row][col] == SHIP:
        board[row][col] = HIT
        return "hit"

    if board[row][col] == EMPTY:
        board[row][col] = MISS
        return "miss"

    return "repeat"

def build_enemy_view(board):
    enemy_view = make_empty_board()

    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            if board[r][c] == HIT:
                enemy_view[r][c] = HIT
            elif board[r][c] == MISS:
                enemy_view[r][c] = MISS
            else:
                enemy_view[r][c] = EMPTY

    return enemy_view

def send_update(conn, your_board, enemy_board, turn, status, last_result=None, last_row=None, last_col=None):

    payload = {
        "type": MSG_UPDATE,
        "your_board": your_board,
        "enemy_board": enemy_board,
        "turn": turn,
        "status": status,
    }

    if last_result is not None:
        payload["last_result"] = last_result
        payload["last_row"] = last_row
        payload["last_col"] = last_col

    send_json(conn, payload)

def is_valid_ship(board, start_row, start_col, length, direction):
    # To check whether a ship can be placed in the intended position
    if direction not in ("H", "V"):
        return False

    if start_row < 0 or start_col < 0:
        return False

    if direction == "H":
        if start_col + length > BOARD_SIZE:
            return False
        for c in range(start_col, start_col + length):
            if board[start_row][c] != EMPTY:
                return False

    elif direction == "V":
        if start_row + length > BOARD_SIZE:
            return False
        for r in range(start_row, start_row + length):
            if board[r][start_col] != EMPTY:
                return False

    return True

def build_board_from_ships(ships):
    """
    Build and validate a full board from a list of ship placements.

    Returns:
    - board if valid
    - None if invalid
    """
    if len(ships) != len(SHIP_SIZES):
        return None

    expected_sizes = sorted(SHIP_SIZES)
    received_sizes = sorted(ship["length"] for ship in ships)

    if received_sizes != expected_sizes:
        return None

    board = make_empty_board()

    for ship in ships:
        row = ship["row"]
        col = ship["col"]
        length = ship["length"]
        direction = ship["direction"]

        if not is_valid_ship(board, row, col, length, direction):
            return None

        place_ship(board, row, col, length, direction)

    return board

def receive_ship_placement(conn, boards, player_label):
    while True:
        msg = receive_json(conn)

        if msg is None:
            boards[player_label] = None
            return

        if msg["type"] != MSG_PLACE_SHIPS:
            send_json(conn, make_error("Expected a PLACE_SHIPS message."))
            continue

        ships = msg.get("ships", [])
        board = build_board_from_ships(ships)

        if board is None:
            send_json(conn, make_error("Invalid ship placement."))
            continue

        boards[player_label] = board
        return

def game_session(conn_p1, conn_p2):
    """
    Main Battleship game loop for one matched pair of players

    This function is the one source of truth for each player's board, hit / miss resolution,
    whose turn it is, and win detection.
    """

    # Assign player roles
    send_json(conn_p1, make_welcome(PLAYER_1))
    send_json(conn_p2, make_welcome(PLAYER_2))

    # Tell both clients to enter ship placement mode
    send_json(conn_p1, {"type": MSG_PLACE_PHASE})
    send_json(conn_p2, {"type": MSG_PLACE_PHASE})

    boards = {
        PLAYER_1: None,
        PLAYER_2: None,
    }

    t1 = threading.Thread(
        target=receive_ship_placement,
        args=(conn_p1, boards, PLAYER_1)
    )
    t2 = threading.Thread(
        target=receive_ship_placement,
        args=(conn_p2, boards, PLAYER_2)
    )

    t1.start()
    t2.start()

    t1.join()
    t2.join()

    board_p1 = boards[PLAYER_1]
    board_p2 = boards[PLAYER_2]

    if board_p1 is None or board_p2 is None:
        conn_p1.close()
        conn_p2.close()
        return

    # Start the real game after both boards are valid
    # TODO: We may want a different way to determine who goes first, for now ill hardcode player 1
    turn = PLAYER_1
    status = "ongoing"

    send_update(
        conn_p1,
        your_board=board_p1,
        enemy_board=build_enemy_view(board_p2),
        turn=turn,
        status=status,
    )

    send_update(
        conn_p2,
        your_board=board_p2,
        enemy_board=build_enemy_view(board_p1),
        turn=turn,
        status=status,
    )

    sockets = {
        PLAYER_1: conn_p1,
        PLAYER_2: conn_p2,
    }

    own_boards = {
        PLAYER_1: board_p1,
        PLAYER_2: board_p2,
    }

    opponent_of = {
        PLAYER_1: PLAYER_2,
        PLAYER_2: PLAYER_1,
    }

    while True:
        active_socket = sockets[turn]
        msg = receive_json(active_socket)

        if msg is None:
            break

        if msg["type"] != MSG_FIRE:
            send_json(active_socket, make_error("Expected a FIRE message."))
            continue

        row = msg["row"]
        col = msg["col"]

        target_player = opponent_of[turn]
        target_board = own_boards[target_player]

        result = apply_shot(target_board, row, col)

        if result == "invalid":
            send_json(active_socket, make_error("Shot is outside the board."))
            continue

        if result == "repeat":
            send_json(active_socket, make_error("That cell was already targeted."))
            continue

        if count_remaining_ship_cells(target_board) == 0:
            status = f"{turn} wins!"
        else:
            turn = target_player

        send_update(
            conn_p1,
            your_board=own_boards[PLAYER_1],
            enemy_board=build_enemy_view(own_boards[PLAYER_2]),
            turn=turn,
            status=status,
            last_result=result,
            last_row=row,
            last_col=col,
        )

        send_update(
            conn_p2,
            your_board=own_boards[PLAYER_2],
            enemy_board=build_enemy_view(own_boards[PLAYER_1]),
            turn=turn,
            status=status,
            last_result=result,
            last_row=row,
            last_col=col,
        )

        if status != "ongoing":
            send_json(conn_p1, make_game_over(status))
            send_json(conn_p2, make_game_over(status))
            break

    conn_p1.close()
    conn_p2.close()