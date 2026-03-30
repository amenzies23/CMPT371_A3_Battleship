# Entry point for the client, start Tkinter app and connect the client to the server

import socket
import json
from shared.constants import (
    HOST,
    PORT,
    BUFFER_SIZE,
    MSG_CONNECT,
)
from shared.messages import send_json

def start_client():

    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        # connecting to server
        client.connect((HOST, PORT))

        print(f"[CONNECTED] Client connected to {HOST}:{PORT}")

        send_json(client, MSG_CONNECT)
        print("[SENT] CONNECT handshake sent.")

    except socket.error as msg:
        print(msg)
        return

    while True:
        data = client.recv(BUFFER_SIZE).decode("utf-8")

        if not data:
            print(f"[DISCONNECTED] Client disconnected from {HOST}:{PORT}")
            break


        # Solution to multiple messages arrive together in one TCP stream,
        # client may have only one?
        clean_data = data.strip().split("\n")[0] if len(data) > BUFFER_SIZE else data

        try:
            msg = json.loads(clean_data)
        except json.decoder.JSONDecodeError:
            print(f"[ERROR] invalid JSON format")
            #client.close()
            break
        print(f"[Received] {msg}")


        client.close()
        # client.send(json.dumps(msg).encode())

        '''       
        msg = input("You: ")
        msg = {
            "type": "chat",
            "text": msg
        }
        client.send(json.dumps(msg).encode())

        json_str = client.recv(BUFFER_SIZE).decode()
        data = json.loads(json_str)
        if data["type"] != "chat":
            break
        print("Server: ", data["text"])
        '''
    client.close()

if __name__ == "__main__":
    start_client()
