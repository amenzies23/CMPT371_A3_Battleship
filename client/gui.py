"""
CMPT 371 A3: TKinter code for rendering both the Lobby and Game GUIs

ChatGPT was used for help with creating the Lobby GUI, including styling the buttons / the general UI for the lobby. It also
helped with styling / displaying the match results. The LobbyGUI class was written in parallel with ChatGPT help, not direclty copy and pasted
Also,
ChatGPT was used to help refine the GameGUI layout and user interaction
flow, especially the placement controls, board display organization, and
post-game prompt behavior. This was used to help get ideas and explanations,
not to directly copy and paste the code.

"""
import tkinter as tk
import json
from tkinter import messagebox, ttk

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
CELL_BORDER = 1
CELL_HIGHLIGHT = 1

# Font styling constants
TOP_STATUS_FONT = ("Arial", 16, "bold")
TOP_META_FONT = ("Arial", 14)
BOARD_TITLE_FONT = ("Arial", 18, "bold")
PLACEMENT_FONT = ("Arial", 13)
BUTTON_FONT = ("Arial", 12)
CELL_FONT = ("Arial", 12)
NOTICE_FONT = ("Arial", 14, "bold")

class LobbyGUI:
    """
    Full pre-game connection menu

    The general flow is as follows: 

    1) Enter username
    2) Confirm existing user inline 
    3) Choose: Start New Game or View Results History
    """

    def __init__(
        self,
        check_user_callback,
        confirm_user_callback,
        fetch_history_callback,
        connect_callback,
    ):
        # 
        self.check_user_callback = check_user_callback
        self.confirm_user_callback = confirm_user_callback
        self.fetch_history_callback = fetch_history_callback
        self.connect_callback = connect_callback
        # Root window setup
        self.root = tk.Tk()
        self.root.title("Battleship - Connection Menu")
        self.root.geometry("900x680")
        self.root.minsize(860, 620)
        # Session / lobby state
        # Gets set to true only when user clicks start new game
        self.start_game_selected = False
        # True once a username is successful
        self.authenticated_username = None
        self.pending_username = None
        self.history_visible = False

        self.status_var = tk.StringVar(value="Enter a username to continue.")
        self.confirm_prompt_var = tk.StringVar(value="")
        self.username_var = tk.StringVar(value="")
        self.welcome_var = tk.StringVar(value="")

        # Build styles and widgets
        self._configure_button_styles()
        self._build_layout()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close_request)

    def _configure_button_styles(self):
        """
        Define ttk styles used in the lobby. This centralizes the style definitions so all buttons / entries have consistent looks
        """
        
        style = ttk.Style(self.root)
        style.theme_use("clam")

        # Primary buttons (Start/History)
        style.configure(
            "Lobby.Primary.TButton",
            font=("Arial", 16, "bold"),
            foreground="#ffffff",
            background="#353535",
            borderwidth=1,
            relief="flat",
            padding=(14, 12),
        )
        style.map(
            "Lobby.Primary.TButton",
            background=[
                ("active", "#4a4a4a"),
                ("pressed", "#2a2a2a"),
                ("disabled", "#2f2f2f"),
            ],
            foreground=[
                ("disabled", "#9a9a9a"),
                ("!disabled", "#ffffff"),
            ],
        )

        # Secondary buttons (Use Username / confirm yes/no)
        style.configure(
            "Lobby.Secondary.TButton",
            font=("Arial", 12, "bold"),
            foreground="#ffffff",
            background="#444444",
            borderwidth=1,
            relief="flat",
            padding=(10, 8),
        )
        style.map(
            "Lobby.Secondary.TButton",
            background=[
                ("active", "#5a5a5a"),
                ("pressed", "#333333"),
                ("disabled", "#3a3a3a"),
            ],
            foreground=[
                ("disabled", "#9a9a9a"),
                ("!disabled", "#ffffff"),
            ],
        )
        
        style.configure(
            "Lobby.Rounded.TEntry",
            fieldbackground="#ffffff",
            foreground="#111111",
            bordercolor="#7a7a7a",
            lightcolor="#7a7a7a",
            darkcolor="#7a7a7a",
            relief="flat",
            padding=(10, 8),
        )
        style.map(
            "Lobby.Rounded.TEntry",
            bordercolor=[("focus", "#9a9a9a"), ("!focus", "#7a7a7a")],
            lightcolor=[("focus", "#9a9a9a"), ("!focus", "#7a7a7a")],
            darkcolor=[("focus", "#9a9a9a"), ("!focus", "#7a7a7a")],
        )
        # This is for the X button in the top right (we may not even need this but I kept it to make it clear to close the game)
        style.configure(
            "Lobby.Close.TButton",
            font=("Arial", 12, "bold"),
            foreground="#ffffff",
            background="#444444",
            borderwidth=1,
            relief="flat",
            padding=(8, 4),
        )
        style.map(
            "Lobby.Close.TButton",
            background=[
                ("active", "#5a5a5a"),
                ("pressed", "#333333"),
                ("disabled", "#3a3a3a"),
            ],
            foreground=[
                ("disabled", "#9a9a9a"),
                ("!disabled", "#ffffff"),
            ],
        )

    def _build_layout(self):
        # Center container
        outer_frame = tk.Frame(self.root)
        outer_frame.pack(fill=tk.BOTH, expand=True)

        # Top-right close X
        self.close_x_button = ttk.Button(
            self.root,
            text="✕",
            style="Lobby.Close.TButton",
            command=self._on_close_request,
            cursor="hand2",
        )
        self.close_x_button.place(relx=1.0, x=-12, y=10, anchor="ne")
        # Main centered panel
        self.container = tk.Frame(outer_frame, padx=24, pady=24)
        self.container.place(relx=0.5, rely=0.5, anchor="center")
        # Title block
        tk.Label(self.container, text="Battleship", font=("Arial", 34, "bold")).pack(pady=(0, 4))
        tk.Label(self.container, text="Connection Menu", font=("Arial", 18)).pack(pady=(0, 22))

        # Username section (hidden after successful login)
        self.username_row = tk.Frame(self.container)
        self.username_row.pack(pady=(0, 8))

        tk.Label(self.username_row, text="Username:", font=("Arial", 16, "bold")).pack(side=tk.LEFT, padx=(0, 10))

        self.username_entry = tk.Entry(
            self.username_row,
            textvariable=self.username_var,
            font=("Arial", 15),
            width=26,
            bg="#ffffff",
            fg="#111111",
            relief="flat",
            bd=0,
            insertbackground="#111111", # caret color
            insertwidth=2, # caret thickness
            highlightthickness=2, # visible focus border
            highlightbackground="#7a7a7a",
            highlightcolor="#ffb74d",
        )
        self.username_entry.pack(side=tk.LEFT, ipady=8)
        self.username_entry.bind("<Return>", lambda _event: self._on_submit_username())

        self.username_button = ttk.Button(
            self.container,
            text="Use Username",
            style="Lobby.Secondary.TButton",
            command=self._on_submit_username,
        )
        self.username_button.pack(pady=(8, 8), ipadx=16, ipady=2)

        # Welcome label (shown only after login)
        self.welcome_label = tk.Label(self.container, textvariable=self.welcome_var, font=("Arial", 17, "bold"))

        tk.Label(self.container, textvariable=self.status_var, font=("Arial", 13), fg="#ffb74d").pack()

        # Existing-user confirmation section
        self.confirm_frame = tk.Frame(self.container)
        tk.Label(self.confirm_frame, textvariable=self.confirm_prompt_var, font=("Arial", 13)).pack(pady=(10, 6))

        confirm_buttons = tk.Frame(self.confirm_frame)
        confirm_buttons.pack()

        self.confirm_yes_button = ttk.Button(
            confirm_buttons,
            text="Yes, use this user",
            style="Lobby.Secondary.TButton",
            command=self._on_confirm_existing_user,
        )
        self.confirm_yes_button.pack(side=tk.LEFT, ipadx=6)

        self.confirm_no_button = ttk.Button(
            confirm_buttons,
            text="No, choose another",
            style="Lobby.Secondary.TButton",
            command=self._on_reject_existing_user,
        )
        self.confirm_no_button.pack(side=tk.LEFT, padx=(8, 0), ipadx=6)

        # Action buttons (shown after login)
        self.actions_frame = tk.Frame(self.container)
        tk.Label(self.actions_frame, text="Choose an action", font=("Arial", 17, "bold")).pack(pady=(14, 10))

        self.start_button = ttk.Button(
            self.actions_frame,
            text="Start New Game",
            style="Lobby.Primary.TButton",
            command=self._on_start_game,
        )
        self.start_button.pack(pady=(0, 12), ipadx=56, ipady=8)

        self.history_button = ttk.Button(
            self.actions_frame,
            text="View Results History",
            style="Lobby.Primary.TButton",
            command=self._on_view_history,
        )
        self.history_button.pack(ipadx=56, ipady=8)

        # History panel (hidden until requested)
        self.history_frame = tk.Frame(self.container)
        tk.Label(self.history_frame, text="Results History", font=("Arial", 15, "bold")).pack(anchor="w", pady=(16, 6))
        self.history_text = tk.Text(
            self.history_frame,
            width=92,
            height=14,
            font=("Courier New", 11),
            state=tk.DISABLED,
            relief=tk.FLAT,
            bd=0,
            highlightthickness=1,
            highlightbackground="#555555",
            highlightcolor="#555555",
            padx=10,
            pady=10,
        )
        self.history_text.pack()
    
    # Helper for status text updates
    def _set_status(self, text):
        self.status_var.set(text)

    # Handle username submission
    def _on_submit_username(self):
        entered_username = self.username_var.get().strip()
        if not entered_username:
            self._set_status("Username cannot be empty.")
            return
        # Network / db check gets delegated to callback from the client controller
        try:
            username_exists = self.check_user_callback(entered_username)
        except Exception as exception:
            self._set_status(f"Error checking username: {exception}")
            return

        # Save the pending username
        self.pending_username = entered_username

        if username_exists:
            self.confirm_prompt_var.set(f"Existing user found: '{entered_username}'. Continue with this user?")
            self.confirm_frame.pack(fill=tk.X, pady=(6, 6))
            self._set_status("Please confirm existing user.")
        else:
            # New username path
            self._finalize_username(entered_username, confirm_existing=True)

    # Helper function when user accepts the existing username prompt
    def _on_confirm_existing_user(self):
        if self.pending_username is None:
            return
        self._finalize_username(self.pending_username, confirm_existing=True)

    # Helper function for user rejecting the existing username prompt
    def _on_reject_existing_user(self):
        self.pending_username = None
        self.confirm_frame.pack_forget()
        self._set_status("Enter a different username.")

    # Complete username creation via callback function, and switch the UI to a post-login state
    def _finalize_username(self, username, confirm_existing):
        try:
            stored_username, was_created = self.confirm_user_callback(username, confirm_existing)
        except Exception as exception:
            self._set_status(f"Could not finalize user: {exception}")
            return

        self.authenticated_username = stored_username
        self.pending_username = None
        self.confirm_frame.pack_forget()

        # Hide username input controls after login
        self.username_row.pack_forget()
        self.username_button.pack_forget()

        # Show welcome message and actions
        self.welcome_var.set(f"Welcome {stored_username}!")
        self.welcome_label.pack(pady=(6, 8))
        self.actions_frame.pack(fill=tk.X, pady=(8, 4))

        if was_created:
            self._set_status(f"New user created: {stored_username}")
        else:
            self._set_status(f"Connected as existing user: {stored_username}")
    # Enter the matchmaking queue and close the lobby if successful 
    def _on_start_game(self):
        if not self.authenticated_username:
            self._set_status("Choose/confirm a username first.")
            return

        try:
            # This asks the client controller to send MSG_CONNECT over the existing TCP socket
            # If the server accepts the queue request, this lobby closes and the game GUI takes over
            self.connect_callback()
        except Exception as exception:
            self._set_status(f"Could not join queue: {exception}")
            return

        self.start_game_selected = True
        self.root.destroy()

    # Helper to format the match history for a user
    def _format_history(self, payload):
        stats = payload.get("stats", {})
        records = payload.get("records", [])
        # Formatting the output in a clean way
        lines = [
            f"User: {self.authenticated_username}",
            "",
            f"Total Games     : {stats.get('total_games', 0)}",
            f"Wins            : {stats.get('wins', 0)}",
            f"Losses          : {stats.get('losses', 0)}",
            f"Total Ships Sunk: {stats.get('total_ships_sunk', 0)}",
            "",
            "Recent Games:",
        ]

        if not records:
            lines.append("  (No games yet)")
        else:
            for index, game_record in enumerate(records, start=1):
                lines.append(
                    f"{index:>2}. vs {game_record.get('opponent', 'Unknown'):<16} "
                    f"{game_record.get('outcome', 'N/A'):<4} "
                    f"sunk={game_record.get('ships_sunk', 0):<2} "
                    f"at {game_record.get('played_at', '')}"
                )

        return "\n".join(lines)

    # Load and view the match history for a "logged-in" user
    def _on_view_history(self):
        if not self.authenticated_username:
            self._set_status("Choose/confirm a username first.")
            return

        try:
            history_payload = self.fetch_history_callback()
        except Exception as exception:
            self._set_status(f"Could not load history: {exception}")
            return

        if not self.history_visible:
            self.history_frame.pack(pady=(8, 0))
            self.history_visible = True

        rendered_history = self._format_history(history_payload)
        self.history_text.config(state=tk.NORMAL)
        self.history_text.delete("1.0", tk.END)
        self.history_text.insert("1.0", rendered_history)
        self.history_text.config(state=tk.DISABLED)

    # Helper function to ask for confirmation before closing the app window
    def _on_close_request(self):
        should_close = messagebox.askyesno(
            "Confirm Exit",
            "Are you sure you want to close the application?",
            parent=self.root,
        )
        if should_close:
            self._on_close()

    def _on_close(self):
        self.start_game_selected = False
        self.root.destroy()

    def start(self):
        self.root.mainloop()
        return self.start_game_selected
    
class GameGUI():
    class GameGUI:
        """
        CMPT 371 A3: Main Battleship gameplay GUI

        This class handles the in-game interface after a player leaves the lobby.
        It manages ship placement, board rendering and update, turn-based attack interaction,
        and the game-over menu.


        """
    def __init__(self,fire_callback=None):
        self.BOARD_SIZE = BOARD_SIZE
        self.root = tk.Tk()
        self.root.title("Battleship")
        self.buttons = []
        self.hits = set()
        self.misses = set()
        self.fire_callback = fire_callback

        # Used to communicate what to do after game over
        self.post_game_action = "exit"  # "menu" or "exit"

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
                cell_button = tk.Button(
                    parent,
                    text=" ",
                    width=BUTTON_WIDTH,
                    height=BUTTON_HEIGHT,
                    font=CELL_FONT,
                    bd=CELL_BORDER,
                    relief=tk.RIDGE,
                    padx=0,
                    pady=0,
                    highlightthickness=CELL_HIGHLIGHT,
                    highlightbackground="#3a3a3a",
                    highlightcolor="#3a3a3a",
                )
                if board_type == "your":
                    cell_button.config(command=lambda r=row, c=col: self._your_clicked(r, c))
                else:
                    cell_button.config(command=lambda r=row, c=col: self._enemy_clicked(r, c))
                cell_button.grid(row=row, column=col, padx=GRID_PADDING, pady=GRID_PADDING)
                row_buttons.append(cell_button)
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
                    highlightthickness=CELL_HIGHLIGHT,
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
                    highlightthickness=CELL_HIGHLIGHT,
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

    # post-game prompt for menu/exit
    def on_game_over(self, status_text):
        self.status_var.set(f"Game over: {status_text}")
        go_menu = messagebox.askyesno(
            "Game Over",
            "Return to main menu?\n\nYes = Main Menu\nNo = Exit",
            parent=self.root,
        )
        self.post_game_action = "menu" if go_menu else "exit"
        self.root.destroy()

    # returns "menu" or "exit"
    def start(self):
        self.root.mainloop()
        return self.post_game_action

    # explicit exit action
    def close(self):
        self.post_game_action = "exit"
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

    def output(self):
        pass

    def on_click(self,x,y):
        selected = json.dumps({"x":x, "y":y})
        self.buttons[x][y].config(state=tk.DISABLED)
