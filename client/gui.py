# Tkinter code for the GUI, draws the board and handles users clicks
import tkinter as tk
import json
from shared.constants import (
    BOARD_SIZE,
    EMPTY,
    SHIP,
    HIT,
    MISS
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
    def __init__(self):
        self.BOARD_SIZE = BOARD_SIZE
        self.root = tk.Tk()
        self.buttons = []
        self.ships = {(1, 1), (3, 4)} # fixed position for now
        self.hits = set()
        self.misses = set()
        self.__generate_map()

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

def main():
    game = GameGUI()
    game.start()

if __name__ == '__main__':
    main()
