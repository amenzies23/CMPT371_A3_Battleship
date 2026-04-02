# Tkinter code for the GUI, draws the board and handles users clicks
import tkinter as tk
import json
from shared.constants import (
    BOARD_SIZE,
    EMPTY,
    SHIP,
    HIT,
    MISS,
    PLAYER_1,
    PLAYER_2
)
BUTTON_WIDTH = 4
BUTTON_HEIGHT = 2
GRID_PADDING = 3
# class CellState(Enum):
#     EMPTY = '~'
#     HIT = 'X'
#     MISS = '.'
#     SHIP = 'O'
#     SUNK = '#'


class GameGUI():
    def __init__(self,fire_callback=None):
        self.BOARD_SIZE = BOARD_SIZE
        self.root = tk.Tk()
        self.root.title("Battleship")
        self.buttons = []
        # self.ships = {(1, 1), (3, 4)} # fixed position for now
        self.hits = set()
        self.misses = set()
        # self.__generate_map()
        self.fire_callback = fire_callback

        # StringVar lets us change label text later without recreating labels.
        self.status_var = tk.StringVar(value="Connecting...")
        self.role_var = tk.StringVar(value="Role: Unknown")
        self.turn_var = tk.StringVar(value="Turn: Unknown")
        # These track what the GUI currently knows.
        self.my_role = None
        self.turn = None
        # self.placement_mode = False

        # Local copies of the two boards for drawing.
        # They are only for display; the server is still the source of truth.
        self.your_board = self._make_empty_board()
        self.enemy_board = self._make_empty_board()

        # Button grids for the two boards.
        self.your_buttons = []
        self.enemy_buttons = []

        # Build all widgets.
        self._build_layout()

    def _make_empty_board(self):
        return [[EMPTY for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]

    def _build_layout(self):
        top_frame = tk.Frame(self.root)
        top_frame.pack(side=tk.TOP, fill=tk.X)

        # status_label = tk.Label(top_frame, textvariable=self.status_var).pack()

        # Label showing whether this client is Player 1 or Player 2.
        status_label = tk.Label(top_frame, textvariable=self.status_var, font=("Arial", 10))
        status_label.pack()

        role_label = tk.Label(top_frame, textvariable=self.role_var, font=("Arial", 10))
        role_label.pack()

        turn_label = tk.Label(top_frame, textvariable=self.turn_var, font=("Arial", 10))
        turn_label.pack()

        boards_frame = tk.Frame(top_frame)
        boards_frame.pack(side=tk.BOTTOM, fill=tk.X)


        #left side your board
        your_frame = tk.Frame(boards_frame)
        your_frame.grid(row=0, column=0, padx=15)

        your_title = tk.Label(your_frame, text="Your Board", font=("Arial", 11, "bold"))
        your_title.pack(pady=5)

        your_grid_frame = tk.Frame(your_frame)
        your_grid_frame.pack()

        # Right side: enemy board.
        enemy_frame = tk.Frame(boards_frame)
        enemy_frame.grid(row=0, column=1, padx=15)

        enemy_title = tk.Label(enemy_frame, text="Enemy Board", font=("Arial", 11, "bold"))
        enemy_title.pack(pady=5)


        enemy_grid_frame = tk.Frame(enemy_frame)
        enemy_grid_frame.pack()

        # Create actual button grids.
        self.your_buttons = self._create_board(your_grid_frame, clickable=False)
        self.enemy_buttons = self._create_board(enemy_grid_frame, clickable=True)

    def _create_board(self, parent, clickable):
        board_buttons = []
        for row in range(self.BOARD_SIZE):
            row_buttons = []
            for col in range(self.BOARD_SIZE):
                btn = tk.Button(parent, text=" ", width=BUTTON_WIDTH, height=BUTTON_HEIGHT)
                if clickable:
                    btn.config(command=lambda r=row, c=col: self._enemy_clicked(r, c))
                btn.grid(row=row, column=col, padx=GRID_PADDING, pady=GRID_PADDING)
                row_buttons.append(btn)
            board_buttons.append(row_buttons)
        return board_buttons

    def _enemy_clicked(self,row,col):
        if self.turn != self.my_role:
            return
        if self.enemy_board[row][col] in (HIT,MISS):
            return

        #button.config(text='H',state=tk.DISABLED)
        self.enemy_buttons[row][col].config(state=tk.DISABLED)

        if self.fire_callback is not None:
            self.fire_callback(row,col)

    def set_role(self,role):
        # update role, either Player 1 or Player 2
        self.my_role = role
        self.role_var.set(f"Role {role}")
        # self._refresh_enemy_buttons()

    def update_boards(self,msg):
        #     "type": MSG_UPDATE,
        #     "your_board": your_board,
        #     "enemy_board": enemy_board,
        #     "turn": turn,
        #     "status": status,
        self.your_board = msg.get("your_board")
        self.enemy_board = msg.get("enemy_board")

        self.turn = msg.get("turn")
        self.turn_var.set(self.turn)

        state = msg.get("state")
        if state is not None:
            self.status_var.set(state)

        self._draw_board()
        self._refresh_enemy_buttons()
    def _draw_board(self):

        # draw my board
        for row in range(self.BOARD_SIZE):
            for col in range(self.BOARD_SIZE):
                value = self.your_board[row][col]
                if value == HIT:
                    text = HIT
                elif value == MISS:
                    text = MISS
                elif value == SHIP:
                    text = SHIP
                else:
                    text = EMPTY
                self.your_buttons[row][col].config(text=text)

        # draw enemy board
        for row in range(self.BOARD_SIZE):
            for col in range(self.BOARD_SIZE):
                value = self.enemy_board[row][col]

                if value == HIT:
                    text = "X"
                elif value == MISS:
                    text = "M"
                else:
                    text = " "

                self.enemy_buttons[row][col].config(text=text)
    def _disable_all_enemy_buttons(self):
        for row in range(self.BOARD_SIZE):
            for col in range(self.BOARD_SIZE):
                self.enemy_buttons[row][col].config(state=tk.DISABLED)

    def _refresh_enemy_buttons(self):

        if self.turn is not None and self.turn != self.my_role:
            self._disable_all_enemy_buttons()
        else:
            for row in range(self.BOARD_SIZE):
                for col in range(self.BOARD_SIZE):
                    cell = self.enemy_board[row][col]
                    state = tk.DISABLED if cell in (HIT,MISS) else tk.ACTIVE
                    self.enemy_buttons[row][col].config(state=state)

    def start(self):
        self.root.mainloop()

    def close(self):
        self.root.destroy()

    def attack(self,row,col,button):
        if (row,col) in self.hits or (row, col) in self.misses:
            return
        if (row,col) in self.ships:
            self.hits.add((row, col))
            button.config(text='H',state=tk.DISABLED)
        else:
            self.misses.add((row,col))
            button.config(text='M', state= tk.DISABLED)
    def __generate_map(self):
        for row in range(self.BOARD_SIZE):
            row_buttons = []
            for col in range(self.BOARD_SIZE):
                btn = tk.Button(self.root, text=" ", width=BUTTON_WIDTH, height=BUTTON_HEIGHT)
                btn.config(command=lambda r=row, c=col, b=btn: self.attack(r, c, b))
                btn.grid(row=row, column=col, padx=GRID_PADDING, pady=GRID_PADDING)
                row_buttons.append(btn)
            self.buttons.append(row_buttons)

    def start(self):
        self.root.mainloop()
    def output(self):
        pass
    def on_click(self,x,y):
        selected = json.dumps({"x":x, "y":y})
        self.buttons[x][y].config(state=tk.DISABLED)
