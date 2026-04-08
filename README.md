# **CMPT 371 A3 Socket Programming `Battleship Game`**

**Course:** CMPT 371 \- Data Communications & Networking  
**Instructor:** Mirza Zaeem Baig  
**Semester:** Spring 2026

## **Group Members**

| Name         | Student ID | Email         |
| :----------- | :--------- | :------------ |
| Alex Menzies | 301563620  | ajm48@sfu.ca  |
| Jingan Huang | 301592542  | jha381@sfu.ca |

## **1. Project Overview & Description**

This project is a multiplayer Battleship game built in Python using **JSON over TCP sockets** and a **Tkinter GUI**.

The system includes:

- a **Lobby GUI** for username setup, history viewing, and matchmaking entry
- a **Game GUI** for ship placement, board display, turn-based attacks, and post-game actions

The server is responsible for matchmaking and all core game logic, including ship placement validation, turn control, attack resolution, sunk-ship detection, and game-over handling.

We also added a simple SQLite database to store usernames and match history.

## **2. System Limitations & Edge Cases**

- **Concurrent Clients**
  - The server uses Python `threading` to handle multiple connected clients and to place matched pairs into independent game sessions.
  - **Limitation:** The proejct is not intended for large-scale deployment with many simultaneous players.

- **JSON Message Handling over TCP**
  - The project uses a custom **JSON message format** at the application layer, where each message includes a `"type"` field together with the data needed for that stage of the game.
  - **Limitation:**
    - The server must manually handle the boundaries of the custom message format.
    - Since the project relies on a fixed buffer size for message handling, correct framing is required to avoid malformed or incomplete JSON parsing.

- **Client Disconnecting**
  - The server checks for disconnected clients during both the lobby stage and the active game session, and closes the affected connection safely.
  - **Limitation:** The system does not support reconnecting to an interrupted match, so a mid-game disconnect ends that session.

- **Validation and Data Integrity**
  - The GUI blocks many invalid actions locally, such as firing out of turn or re-clicking an already targeted cell, by disabling clickable buttons.
  - **Limitation:** The server still performs the final validation for usernames, ship placement, turn order, and attacks, since a modified client could still attempt to send invalid requests.

- **Network Delay / Latency**
  - The project was mainly tested in a local environment (`127.0.0.1:5050`), so high-latency behavior was not a main focus.
  - **Limitation:**
    - There is no latency compensation mechanism.
    - There is no reconnection support after a dropped connection.

## **3\. Video Demo**

[**▶️ Battleship Demo on YouTube**](https://youtu.be/5TYASmz496E)

## **4. Prerequisites**

To run this project, you need:

- **Python 3.10** or higher
- No external pip packages
- Standard libraries only (`socket`, `threading`, `json`, `sqlite3`, `tkinter`)

## **5. Run Guide**

### **Step 1: Start the Server**

Open your terminal and navigate to the project folder. The server binds to 127.0.0.1 on port 5050\.

```bash
python -m server.server
# Console output: "[STARTING] Server is listening on 127.0.0.1:5050"
```

### **Step 2: Connect Player 1**

Open a **new** terminal window (keep the server running). Run the client script to start the first client.

```bash
python -m client.client
```

### **Step 3: Connect Player 2**

Open a **third** terminal window. Run the client script again to start the second client.

```bash
python -m client.client

```

## **6. Gameplay**

The user will first see the main menu (LobbyGUI) screen. This is where you will enter a username. If you enter an existing username, you will be prompted if you want to connect to this user. If not, you can enter a new username. After confirming a username, you can either start a game, or view a list of this usernames match history.

Gameplay will begin by two players entering their usernames, and selecting "Start new game".

After two players are matched, both clients enter the Game GUI.  
Each player must first place and confirm all ships on their own board.  
The game only starts after **both players** complete ship placement.

Once the match begins:

- each player sees their own board and a hidden enemy board
- players attack by clicking the enemy board during their turn
- the server updates both clients after every move
- the game ends when one player sinks all enemy ships

At the end of the match, the player may:

- return to the main menu
- exit the application

## **7. Academic Integrity**

### **GenAI Usage**

- ChatGPT was used to help refine parts of the server/client flow, GUI structure, debugging, and documentation.
- This was used for ideas, explanations, and writing support, not to directly copy and paste a finished solution.
