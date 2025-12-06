import json
import random
import time
import argparse
import websocket
from datetime import datetime
from locust import HttpUser, TaskSet, task, between
import threading
import csv

# pip install websocket-client

# -------------------------------
# Parse command-line arguments
# -------------------------------
parser = argparse.ArgumentParser(description="Locust Chat Load Test")
parser.add_argument("--host", type=str, default="localhost", help="Host IP or domain of API Gateway")
parser.add_argument("--csv", type=str, default="ws_metrics.csv", help="CSV file to save WebSocket metrics")
args, unknown = parser.parse_known_args()

HOST = args.host
WS_URL = f"{args.host.replace('http://', 'ws://').replace('https://', 'wss://')}/api/ws"
CSV_FILE = args.csv

# -------------------------------
# Helper functions
# -------------------------------
def websocket_listener_sync(user_id, token, csv_file):
    ws_url = f"{WS_URL}/{user_id}?token={token}"
    try:
        ws = websocket.WebSocket()
        ws.connect(ws_url)
        print(f"[WS] Connected as {user_id}")
        while True:
            try:
                message_str = ws.recv()
                message = json.loads(message_str)
                # Record latency if message has timestamp
                if "message" in message and "timestamp" in message["message"]:
                    print(f"[WS] Received message for {user_id}: {message}")
                    sent_time = datetime.fromisoformat(message["message"]["timestamp"])
                    latency = (datetime.utcnow() - sent_time).total_seconds() * 1000  # ms
                    with open(f"{csv_file}.csv", "a", newline="") as f:
                        writer = csv.writer(f)
                        writer.writerow([datetime.utcnow().isoformat(), user_id, message["message"]["conversation_id"], latency])
            except websocket.WebSocketConnectionClosedException:
                print(f"[WS] Connection closed for {user_id}")
                break
            except Exception as e:
                print(f"[WS] Error: {e}")
                break
    except Exception as e:
        print(f"[WS] Could not connect for {user_id}: {e}")

def start_ws_listener_in_thread(user_id, token):
    threading.Thread(target=websocket_listener_sync, args=(user_id, token, CSV_FILE), daemon=True).start()

# -------------------------------
# Locust TaskSet 
# -------------------------------
class ChatTasks(TaskSet):
    user_counter = 0
    MAX_USER_ID = None
    ready_counter = 0
    all_ready = False

    def on_start(self):
        if ChatTasks.MAX_USER_ID is None:
            ChatTasks.MAX_USER_ID = self.user.environment.runner.target_user_count
            
        self.user_id_num = ChatTasks.user_counter
        ChatTasks.user_counter += 1
        self.user_id = None
        self.password = "TestPassword123!"
        self.username = f"user_{self.user_id_num}"
        self.email = f"{self.username}@example.com"
        self.token = None
        self.conversations = []

        self.register_user()
        self.login_user()
        ChatTasks.ready_counter += 1

        if self.user_id and self.token:
            start_ws_listener_in_thread(self.user_id, self.token)
            
        while ChatTasks.ready_counter < self.user.environment.runner.target_user_count:
            time.sleep(0.1)
        ChatTasks.all_ready = True
        print(f"[READY] All users are ready.")

    def register_user(self):
        url = "/api/register"
        payload = {"email": self.email, "password": self.password, "name": self.username}
        resp = self.client.post(url, json=payload)
        if resp.status_code == 200:
            print(f"[REGISTER] {self.username} registered successfully")
        else:
            print(f"[REGISTER] {self.username} may already exist: {resp.text}")

    def login_user(self):
        url = "/api/login"
        payload = {"email": self.email, "password": self.password}
        resp = self.client.post(url, json=payload)
        if resp.status_code == 200:
            self.token = resp.json()["access_token"]
            self.user_id = resp.json()["user"]["id"]
            print(f"[LOGIN] {self.email} logged in successfully")
        else:
            print(f"[LOGIN] Failed for {self.email}: {resp.text}")

    @task
    def create_conversation_and_send_messages(self):
        if ChatTasks.all_ready is False:
            return  # wait until all users are ready
        if self.user_id_num == 0:
            return  # user_0 does nothing

        partner_email = f"user_{self.user_id_num - 1}@example.com"
        url = "/api/conversations"
        payload = {
            "participant_emails": [self.email, partner_email],
            "group_name": f"conv_{self.user_id}_with_{partner_email}"
        }
        headers = {"Authorization": f"Bearer {self.token}"}
        try:
            resp = self.client.post(url, json=payload, headers=headers)
            if resp.status_code == 200:
                conv_id = resp.json().get("conversation", {}).get("id", f"conv_{self.user_id}")
                self.conversations.append(conv_id)
                print(f"[CONV] {self.user_id} created conversation {conv_id}")
                num_messages = 10
                for i in range(num_messages):
                    content = f"Hello {i} from {self.user_id}"
                    self.send_message(conv_id, content)
                    time.sleep(1.0)
            else:
                print(f"[CONV] Failed to create conversation for {self.user_id}: {resp.text}")
        except Exception as e:
            print(f"[CONV] Exception for {self.user_id}: {type(e).__name__}: {e}")

    def send_message(self, conv_id, content):
        url = f"/api/conversations/{conv_id}/messages"
        payload = {
            "sender_id": self.user_id,
            "content": content
        }
        headers = {"Authorization": f"Bearer {self.token}"}
        resp = self.client.post(url, json=payload, headers=headers)
        if resp.status_code == 200:
            print(f"[MSG] {self.email} sent message to {conv_id}")
        else:
            print(f"[MSG] Failed for {self.email}: {resp.text}")

class ChatUser(HttpUser):
    tasks = [ChatTasks]
    wait_time = between(1, 3)