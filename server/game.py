"""
CMPT 371 A3: Battleship Game Session Logic
Architecture: Server-side JSON over TCP game state management
"""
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
    # Return a new BOARD_SIZE x BOARD_SIZE grid initialied with empty cells
    return [[EMPTY for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]

def place_ship(board, start_row, start_col, length, direction):
    # Mutate the board by placing a ship of 'length'
    # Makes the assumption that the calling function validated the ship placement
    if direction == "H":
        for c in range(start_col, start_col + length):
            board[start_row][c] = SHIP
    elif direction == "V":
        for r in range(start_row, start_row + length):
            board[r][start_col] = SHIP

def count_remaining_ship_cells(board):
    # Count how many ship cells are still un-hit on a board, used for win-detection
    count = 0
    for row in board:
        for cell in row:
            if cell == SHIP:
                count += 1
    return count

def apply_shot(board, row, col):
    # Apply one shot to the target board and return the outcome string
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
    # Build the view of the enemy's board, this only displays HIT/MISS 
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

def make_ship_cells(start_row, start_col, length, direction):
    # Convert one ship placement into an explicit list of (row,col) coordinates
    cells = []
    for i in range(length):
        row = start_row + (i if direction == "V" else 0)
        col = start_col + (i if direction == "H" else 0)
        cells.append((row, col))
    return cells

def get_sunk_cells(board, fleet):
    # Return a set of all cells that belong to a fully sunk ship
    sunk = set()
    for ship_cells in fleet:
        if all(board[row][col] == HIT for row, col in ship_cells):
            sunk.update(ship_cells)
    return sunk

def serialize_cells(cells):
    # Convert a set / list of tuple coordinates into a JSON-safe list of [row,col] pairs
    return [[row, col] for (row, col) in sorted(cells)]

def send_update(
    conn,
    your_board,
    enemy_board,
    turn,
    status,
    last_result=None,
    last_row=None,
    last_col=None,
    your_sunk=None,
    enemy_sunk=None,
):
    """
    Send a fulll state update packet to one client

    This includes:
    - their own board
    - enemy board
    - whose turn it is
    - global game status text
    - optional last-shot results metadata
    - sunk-cell updates
    """
    payload = {
        "type": MSG_UPDATE,
        "your_board": your_board,
        "enemy_board": enemy_board,
        "turn": turn,
        "status": status,
        "your_sunk": serialize_cells(your_sunk or set()),
        "enemy_sunk": serialize_cells(enemy_sunk or set()),
    }
    # Add last shot details only when provided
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
    # Build and validate one player's submitted board from ship metadata payload

    # Ensure the exact number of ships defined is submitted
    if len(ships) != len(SHIP_SIZES):
        return None, None

    # Must aubmit exactly the expected ship lengths
    expected_sizes = sorted(SHIP_SIZES)
    received_sizes = sorted(ship["length"] for ship in ships)
    if received_sizes != expected_sizes:
        return None, None

    board = make_empty_board()
    fleet = []

    # Validate and place each ship
    for ship in ships:  
        row = ship["row"]
        col = ship["col"]
        length = ship["length"]
        direction = ship["direction"]

        if not is_valid_ship(board, row, col, length, direction):
            return None, None

        place_ship(board, row, col, length, direction)
        fleet.append(make_ship_cells(row, col, length, direction))

    return board, fleet

def receive_ship_placement(conn, boards, fleets, player_label):
    """
    Wait for one player to send a valid MSG_PLACE_SHIPS packet

    This function is run on a thread per player during the placement phase (allowing both player to
    place their ships at the same time)

    On success, it writes board / fleet into shared dicts
    On failure/disconnect, stores None for that player
    """
    while True:
        msg = receive_json(conn)

        # Client disconnected during placement
        if msg is None:
            boards[player_label] = None
            fleets[player_label] = None
            return
        # Enforce expected protocol message type
        if msg["type"] != MSG_PLACE_SHIPS:
            send_json(conn, make_error("Expected a PLACE_SHIPS message."))
            continue

        ships = msg.get("ships", [])
        board, fleet = build_board_from_ships(ships)

        # Reject invalid board and let client retry
        if board is None:
            send_json(conn, make_error("Invalid ship placement."))
            continue

        boards[player_label] = board
        fleets[player_label] = fleet
        return
    
def count_sunk_ships(target_board, target_fleet):
    # Count number of ships fully sunk on target_board
    sunk_ship_count = 0
    for ship_cells in target_fleet:
        if all(target_board[row][col] == HIT for row, col in ship_cells):
            sunk_ship_count += 1
    return sunk_ship_count

def game_session(conn_p1, conn_p2, username_p1=None, username_p2=None, on_game_end=None):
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

    boards = {PLAYER_1: None, PLAYER_2: None}
    fleets = {PLAYER_1: None, PLAYER_2: None}

    # Separate threads for the placemenet phase to allow parallel placement
    t1 = threading.Thread(target=receive_ship_placement, args=(conn_p1, boards, fleets, PLAYER_1))
    t2 = threading.Thread(target=receive_ship_placement, args=(conn_p2, boards, fleets, PLAYER_2))
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    board_p1 = boards[PLAYER_1]
    board_p2 = boards[PLAYER_2]
    fleet_p1 = fleets[PLAYER_1]
    fleet_p2 = fleets[PLAYER_2]

    if board_p1 is None or board_p2 is None:
        conn_p1.close()
        conn_p2.close()
        return

    # Start the real game after both boards are valid
    turn = PLAYER_1
    status = "ongoing"

    send_update(
        conn_p1,
        your_board=board_p1,
        enemy_board=build_enemy_view(board_p2),
        turn=turn,
        status=status,
        your_sunk=get_sunk_cells(board_p1, fleet_p1),
        enemy_sunk=get_sunk_cells(board_p2, fleet_p2),
    )
    send_update(
        conn_p2,
        your_board=board_p2,
        enemy_board=build_enemy_view(board_p1),
        turn=turn,
        status=status,
        your_sunk=get_sunk_cells(board_p2, fleet_p2),
        enemy_sunk=get_sunk_cells(board_p1, fleet_p1),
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

    # Turn loop
    while True:
        active_socket = sockets[turn]
        msg = receive_json(active_socket)
        # Active player disconnected
        if msg is None:
            break
        # Only FIRE messages allowed in the turn loop
        if msg["type"] != MSG_FIRE:
            send_json(active_socket, make_error("Expected a FIRE message."))
            continue

        row = msg["row"]
        col = msg["col"]

        target_player = opponent_of[turn]
        target_board = own_boards[target_player]
        # Apply shot to the enemy board
        result = apply_shot(target_board, row, col)

        if result == "invalid":
            send_json(active_socket, make_error("Shot is outside the board."))
            continue

        if result == "repeat":
            send_json(active_socket, make_error("That cell was already targeted."))
            continue
        # Win check after a successful hit/miss resolution
        if count_remaining_ship_cells(target_board) == 0:
            status = f"{turn} wins!"
        else:
            turn = target_player
        # Send synchronized state to both players
        send_update(
            conn_p1,
            your_board=own_boards[PLAYER_1],
            enemy_board=build_enemy_view(own_boards[PLAYER_2]),
            turn=turn,
            status=status,
            last_result=result,
            last_row=row,
            last_col=col,
            your_sunk=get_sunk_cells(own_boards[PLAYER_1], fleet_p1),
            enemy_sunk=get_sunk_cells(own_boards[PLAYER_2], fleet_p2),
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
            your_sunk=get_sunk_cells(own_boards[PLAYER_2], fleet_p2),
            enemy_sunk=get_sunk_cells(own_boards[PLAYER_1], fleet_p1),
        )
        # End match once status changes from ongoing
        # This involves gathering the stats of the game and storing it for this username in the database, then ending the game session
        if status != "ongoing":
            send_json(conn_p1, make_game_over(status))
            send_json(conn_p2, make_game_over(status))

            # Persist match summary if callback/usernames were provided.
            if on_game_end is not None and username_p1 and username_p2:
                winner_username = username_p1 if status.startswith(PLAYER_1) else username_p2

                # p1 sinks ships on p2 board; p2 sinks ships on p1 board.
                p1_ships_sunk = count_sunk_ships(own_boards[PLAYER_2], fleet_p2)
                p2_ships_sunk = count_sunk_ships(own_boards[PLAYER_1], fleet_p1)

                on_game_end(
                    {
                        "username_p1": username_p1,
                        "username_p2": username_p2,
                        "winner_username": winner_username,
                        "p1_ships_sunk": p1_ships_sunk,
                        "p2_ships_sunk": p2_ships_sunk,
                    }
                )

            break

    conn_p1.close()
    conn_p2.close()