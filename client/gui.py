# Tkinter code for the GUI, draws the board and handles users clicks
import tkinter as tk
import json
from tkinter import messagebox

from shared.constants import (
    BOARD_SIZE,
    EMPTY,
    SHIP,
    HIT,
    MISS,
    SHIP_SIZES
)
BUTTON_WIDTH = 4
BUTTON_HEIGHT = 2
GRID_PADDING = 2

# Font styling constants
TOP_STATUS_FONT = ("Arial", 16, "bold")
TOP_META_FONT = ("Arial", 14)
BOARD_TITLE_FONT = ("Arial", 18, "bold")
PLACEMENT_FONT = ("Arial", 13)
BUTTON_FONT = ("Arial", 12)
CELL_FONT = ("Arial", 12)
NOTICE_FONT = ("Arial", 14, "bold")

class GameGUI():
    def __init__(self,fire_callback=None):
        self.BOARD_SIZE = BOARD_SIZE
        self.root = tk.Tk()
        self.root.title("Battleship")
        self.buttons = []
        self.hits = set()
        self.misses = set()
        self.fire_callback = fire_callback

        # StringVar lets us change label text later without recreating labels.
        self.status_var = tk.StringVar(value="Connecting...")
        self.role_var = tk.StringVar(value="Role: Unknown")
        self.turn_var = tk.StringVar(value="Turn: Unknown")
        # These track what the GUI currently knows.
        self.my_role = None
        self.turn = None

        # Local copies of the two boards for drawing.
        # They are only for display; the server is still the source of truth.
        self.your_board = self._make_empty_board()
        self.enemy_board = self._make_empty_board()

        # Button grids for the two boards.
        self.your_buttons = []
        self.enemy_buttons = []

        # Placement mode state
        self.placement_mode = False
        self.placement_sent = False
        self.remaining_ships = []
        self.selected_ship_idx = None
        self.selected_direction = "H"
        self.placed_ships = []
        self.submit_ships_callback = None

        # Sunk cells state (comes from server updates)
        self.your_sunk_cells = set()
        self.enemy_sunk_cells = set()

        # Visual defaults used when resetting cell styles
        self.normal_font = CELL_FONT
        self.sunk_font = ("Arial", 12, "bold")
        self.default_bg = None
        self.default_fg = None

        # Timer handle for temporary notices
        self.notice_var = tk.StringVar(value="")
        self._notice_job = None

        # Build all widgets.
        self._build_layout()

    def _make_empty_board(self):
        return [[EMPTY for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]

    def _build_layout(self):
        top_frame = tk.Frame(self.root)
        top_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        # Top information area text
        tk.Label(top_frame, textvariable=self.status_var, font=TOP_STATUS_FONT).pack(pady=(10, 2))
        tk.Label(top_frame, textvariable=self.role_var, font=TOP_META_FONT).pack()
        tk.Label(top_frame, textvariable=self.turn_var, font=TOP_META_FONT).pack(pady=(0, 8))
        tk.Label(top_frame, textvariable=self.notice_var, font=NOTICE_FONT, fg="#ff453a").pack(pady=(2, 8))

        # Placement controls container - only populated during placement phase
        self.placement_frame = tk.Frame(top_frame)
        self.placement_frame.pack(side=tk.TOP, fill=tk.X, pady=6)

        # Two-board layout container
        boards_frame = tk.Frame(top_frame)
        boards_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        # Player board section
        your_frame = tk.Frame(boards_frame)
        your_frame.grid(row=0, column=0, padx=8, sticky="n")
        tk.Label(your_frame, text="Your Board", font=BOARD_TITLE_FONT).pack(pady=6)
        your_grid_frame = tk.Frame(your_frame)
        your_grid_frame.pack()

        # Enemy board section
        enemy_frame = tk.Frame(boards_frame)
        enemy_frame.grid(row=0, column=1, padx=8, sticky="n")
        tk.Label(enemy_frame, text="Enemy Board", font=BOARD_TITLE_FONT).pack(pady=6)
        enemy_grid_frame = tk.Frame(enemy_frame)
        enemy_grid_frame.pack()

        # Create each board once
        self.your_buttons = self._create_board(your_grid_frame, board_type="your")
        self.enemy_buttons = self._create_board(enemy_grid_frame, board_type="enemy")

        self.default_bg = self.your_buttons[0][0].cget("bg")
        self.default_fg = self.your_buttons[0][0].cget("fg")

        # Keep window in screen bounds
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        self.root.geometry(f"{min(1350, sw - 40)}x{min(760, sh - 120)}")


    def _create_board(self, parent, board_type):
        board_buttons = []
        for row in range(self.BOARD_SIZE):
            row_buttons = []
            for col in range(self.BOARD_SIZE):
                btn = tk.Button(
                    parent,
                    text=" ",
                    width=BUTTON_WIDTH,
                    height=BUTTON_HEIGHT,
                    font=CELL_FONT
                )
                if board_type == "your":
                    btn.config(command=lambda r=row, c=col: self._your_clicked(r, c))
                else:
                    btn.config(command=lambda r=row, c=col: self._enemy_clicked(r, c))
                btn.grid(row=row, column=col, padx=GRID_PADDING, pady=GRID_PADDING)
                row_buttons.append(btn)
            board_buttons.append(row_buttons)
        return board_buttons
    
    def enter_placement_mode(self, submit_ships_callback):
        # Enable ship placement UI and reset placement state
        self.submit_ships_callback = submit_ships_callback
        self.placement_mode = True
        self.placement_sent = False
        self.remaining_ships = list(SHIP_SIZES)
        self.selected_ship_idx = 0 if self.remaining_ships else None
        self.selected_direction = "H"
        self.placed_ships = []
        self.your_board = self._make_empty_board()
        self.status_var.set("Place all ships, then click Confirm Placement.")
        self._render_placement_controls()
        self._draw_board()
        self._refresh_enemy_buttons()

    def _render_placement_controls(self):
        # Render ship selection, rotate button, and confirm button
        for w in self.placement_frame.winfo_children():
            w.destroy()

        if not self.placement_mode:
            return

        tk.Label(self.placement_frame, 
                 text=f"Direction: {self.selected_direction}", 
                 font=PLACEMENT_FONT).grid(row=0, column=0, padx=6)
        tk.Button(self.placement_frame, 
                  text="Rotate", font=BUTTON_FONT, 
                  command=self._toggle_direction).grid(row=0, column=1, padx=6)
        tk.Label(self.placement_frame, 
                 text="Ships:", 
                 font=PLACEMENT_FONT).grid(row=0, column=2, padx=10)

        # One button per unplaced ship
        for ship_index, ship_length in enumerate(self.remaining_ships):
            selected = ship_index == self.selected_ship_idx
            tk.Button(
                self.placement_frame,
                text=f"{ship_length}" + (" *" if selected else ""),
                command=lambda idx=ship_index: self._select_ship(idx),
                width=4,
            ).grid(row=0, column=3 + ship_index, padx=2)

        confirm_state = tk.NORMAL if not self.remaining_ships and not self.placement_sent else tk.DISABLED
        tk.Button(
            self.placement_frame,
            text="Confirm Placement",
            state=confirm_state,
            command=self._confirm_placement,
        ).grid(row=0, column=20, padx=8)

    def _toggle_direction(self):
        # Switch selected ship orientation between horizontal and vertical
        self.selected_direction = "V" if self.selected_direction == "H" else "H"
        self._render_placement_controls()

    def _select_ship(self, idx):
        # Select which remaining ship size is selected for placement
        self.selected_ship_idx = idx
        self._render_placement_controls()

    def _can_place_ship(self, row, col, length, direction):
        # Valid bounds and overlap rules for a ship placement
        if direction == "H":
            if col + length > self.BOARD_SIZE:
                return False
            return all(self.your_board[row][c] == EMPTY for c in range(col, col + length))
        if direction == "V":
            if row + length > self.BOARD_SIZE:
                return False
            return all(self.your_board[r][col] == EMPTY for r in range(row, row + length))
        return False

    def _place_ship(self, row, col, length, direction):
        # Write ship cells to 'your_board' and append ship metadata payload
        if direction == "H":
            for c in range(col, col + length):
                self.your_board[row][c] = SHIP
        else:
            for r in range(row, row + length):
                self.your_board[r][col] = SHIP

        self.placed_ships.append(
            {"row": row, "col": col, "length": length, "direction": direction}
        )

    def _your_clicked(self, row, col):
        # Handles clicks on own board during placement phase
        if not self.placement_mode or self.placement_sent:
            return
        if self.selected_ship_idx is None or not self.remaining_ships:
            return

        length = self.remaining_ships[self.selected_ship_idx]
        if not self._can_place_ship(row, col, length, self.selected_direction):
            self.status_var.set("Invalid placement. Try another cell/direction.")
            return

        self._place_ship(row, col, length, self.selected_direction)
        self.remaining_ships.pop(self.selected_ship_idx)

        if self.remaining_ships:
            self.selected_ship_idx = 0
            self.status_var.set("Ship placed. Continue placing remaining ships.")
        else:
            self.selected_ship_idx = None
            self.status_var.set("All ships placed. Click Confirm Placement.")

        self._render_placement_controls()
        self._draw_board()

    def _confirm_placement(self):
        # Submit ship layout to server after user confirmation
        if self.placement_sent or self.remaining_ships:
            return

        ok = messagebox.askyesno("Confirm Placement", "Submit ship layout?")
        if not ok:
            return

        self.placement_sent = True
        self.status_var.set("Ships submitted. Waiting for other player...")
        self._render_placement_controls()

        if self.submit_ships_callback is not None:
            self.submit_ships_callback(self.placed_ships)

    def _enemy_clicked(self,row,col):
        if self.placement_mode:
            return
        if self.turn != self.my_role:
            return
        if self.enemy_board[row][col] in (HIT,MISS):
            return

        self.enemy_buttons[row][col].config(state=tk.DISABLED)

        if self.fire_callback is not None:
            self.fire_callback(row,col)

    def set_role(self,role):
        # update role, either Player 1 or Player 2
        self.my_role = role
        self.role_var.set(f"Role: {role}")
        # self._refresh_enemy_buttons()

    def _show_notice(self, text, ms=2500):
        self.notice_var.set(text)
        if self._notice_job is not None:
            self.root.after_cancel(self._notice_job)
        self._notice_job = self.root.after(ms, lambda: self.notice_var.set(""))

    def update_boards(self, msg):
        prev_your_sunk = set(self.your_sunk_cells)
        prev_enemy_sunk = set(self.enemy_sunk_cells)

        self.your_board = msg.get("your_board", self.your_board)
        self.enemy_board = msg.get("enemy_board", self.enemy_board)
        self.your_sunk_cells = {tuple(c) for c in msg.get("your_sunk", [])}
        self.enemy_sunk_cells = {tuple(c) for c in msg.get("enemy_sunk", [])}

        # Detect newly sunk ship events using sunk cell count differences
        if len(self.enemy_sunk_cells) > len(prev_enemy_sunk):
            self._show_notice("You sunk an enemy ship!")
        elif len(self.your_sunk_cells) > len(prev_your_sunk):
            self._show_notice("Your ship was sunk!")
            
        self.turn = msg.get("turn")
        self.turn_var.set(f"Turn: {self.turn}")

        status = msg.get("status")
        if status is not None:
            self.status_var.set(status)

        # Once gameplay updates arrive, placement UI is done
        self.placement_mode = False
        for w in self.placement_frame.winfo_children():
            w.destroy()

        self._draw_board()
        self._refresh_enemy_buttons()

    def _draw_board(self):
        # Re draw all cells for both boards based on current local board state
        # draw my board
        for row in range(self.BOARD_SIZE):
            for col in range(self.BOARD_SIZE):
                value = self.your_board[row][col]
                is_sunk = (row, col) in self.your_sunk_cells

                if is_sunk:
                    text = "☠"
                elif value == HIT:
                    text = "X"
                elif value == MISS:
                    text = "M"
                elif value == SHIP:
                    text = "S"
                else:
                    text = " "

                self.your_buttons[row][col].config(
                    text=text,
                    fg=("#ff3b30" if is_sunk else self.default_fg),
                    font=(self.sunk_font if is_sunk else self.normal_font),
                    highlightthickness=(2 if is_sunk else 0),
                    highlightbackground=("#ff3b30" if is_sunk else self.default_bg),
                    highlightcolor=("#ff3b30" if is_sunk else self.default_bg),
                )

        # draw enemy board
        for row in range(self.BOARD_SIZE):
            for col in range(self.BOARD_SIZE):
                value = self.enemy_board[row][col]
                is_sunk = (row, col) in self.enemy_sunk_cells

                if is_sunk:
                    text = "☠"
                elif value == HIT:
                    text = "X"
                elif value == MISS:
                    text = "M"
                else:
                    text = " "

                self.enemy_buttons[row][col].config(
                    text=text,
                    fg=("#ff3b30" if is_sunk else "white"),
                    font=(self.sunk_font if is_sunk else self.normal_font),
                    highlightthickness=(2 if is_sunk else 0),
                    highlightbackground=("#ff3b30" if is_sunk else self.default_bg),
                    highlightcolor=("#ff3b30" if is_sunk else self.default_bg),
                )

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
