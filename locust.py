import asyncio
import json
import random
import time
import argparse
import websockets
from datetime import datetime
from locust import HttpUser, TaskSet, task, between
import threading
import csv

# locust -f locust.py --host http://34.14.74.139:30642 --csv results --html report.html --headless -u 10 -r 2 -t 1m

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
async def websocket_listener(user_id, token, csv_file):
    """Listen to incoming messages via WebSocket and record latency"""
    async with websockets.connect(f"{WS_URL}/{user_id}?token={token}") as ws:
        print(f"[WS] Connected as {user_id}")
        while True:
            try:
                message_str = await ws.recv()
                message = json.loads(message_str)
                # Record latency if message has timestamp
                if "message" in message and "timestamp" in message["message"]:
                    sent_time = datetime.fromisoformat(message["message"]["timestamp"])
                    latency = (datetime.utcnow() - sent_time).total_seconds() * 1000  # ms
                    with open(csv_file, "a", newline="") as f:
                        writer = csv.writer(f)
                        writer.writerow([datetime.utcnow().isoformat(), user_id, message["message"]["conversation_id"], latency])
            except websockets.ConnectionClosed:
                print(f"[WS] Connection closed for {user_id}")
                break
            except Exception as e:
                print(f"[WS] Error: {e}")
                break

def start_ws_listener_in_thread(user_id, token):
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    asyncio.run_coroutine_threadsafe(websocket_listener(user_id, token, CSV_FILE), loop)

# -------------------------------
# Locust TaskSet 
# -------------------------------
class ChatTasks(TaskSet):
    ready_counter = 0
    all_ready = False
    user_counter = 0
    MAX_USER_ID = None

    def on_start(self):
        # Set MAX_USER_ID once, for all users
        if ChatTasks.MAX_USER_ID is None:
            ChatTasks.MAX_USER_ID = self.user.environment.runner.target_user_count

        print(f"[CONFIG] Host: {HOST}, WS_URL: {WS_URL}, CSV_FILE: {CSV_FILE}, MAX_USER_ID: {ChatTasks.MAX_USER_ID}")

        self.user_id_num = ChatTasks.user_counter
        ChatTasks.user_counter += 1
        self.user_id = f"user_{self.user_id_num}"
        self.password = "TestPassword123!"
        self.email = f"{self.user_id}@example.com"
        self.token = None
        self.conversations = []

        self.register_user()
        self.login_user()

        ChatTasks.ready_counter += 1

        while ChatTasks.ready_counter < self.user.environment.runner.target_user_count:
            time.sleep(0.1)
        ChatTasks.all_ready = True
        print(f"[READY] All users are ready.")

        threading.Thread(target=start_ws_listener_in_thread, args=(self.user_id, self.token), daemon=True).start()

    def register_user(self):
        url = "/api/register"
        payload = {"email": self.email, "password": self.password, "name": self.user_id}
        resp = self.client.post(url, json=payload)
        if resp.status_code == 200:
            print(f"[REGISTER] {self.user_id} registered successfully")
        else:
            print(f"[REGISTER] {self.user_id} may already exist: {resp.text}")

    def login_user(self):
        url = "/api/login"
        payload = {"email": self.email, "password": self.password}
        resp = self.client.post(url, json=payload)
        if resp.status_code == 200:
            self.token = resp.json()["access_token"]
            print(f"[LOGIN] {self.user_id} logged in successfully")
        else:
            print(f"[LOGIN] Failed for {self.user_id}: {resp.text}")

    @task
    def create_conversation_and_send_messages(self):
        if not ChatTasks.all_ready:
            return
        prev_id = (self.user_id_num - 1) % ChatTasks.MAX_USER_ID
        next_id = (self.user_id_num + 1) % ChatTasks.MAX_USER_ID
        partner_emails = [f"user_{prev_id}@example.com", f"user_{next_id}@example.com"]

        url = "/api/conversations"
        payload = {
            "participant_emails": [self.email] + partner_emails,
            "group_name": f"conv_{self.user_id}"
        }
        headers = {"Authorization": f"Bearer {self.token}"}
        resp = self.client.post(url, json=payload, headers=headers)
        if resp.status_code == 200:
            print(f"[CONV] response: {resp.json()}")
            conv_id = resp.json().get("conversation", {}).get("id", f"conv_{self.user_id}")
            self.conversations.append(conv_id)
            print(f"[CONV] {self.user_id} created conversation {conv_id}")
        else:
            print(f"[CONV] Failed to create conversation for {self.user_id}: {resp.text}")

    def send_message(self, conv_id, content):
        url = f"/api/conversations/{conv_id}/messages"
        payload = {
            "sender_id": self.user_id,
            "content": content
        }
        headers = {"Authorization": f"Bearer {self.token}"}
        resp = self.client.post(url, json=payload, headers=headers)
        if resp.status_code == 200:
            print(f"[MSG] {self.user_id} sent message to {conv_id}")
        else:
            print(f"[MSG] Failed for {self.user_id}: {resp.text}")

class ChatUser(HttpUser):
    tasks = [ChatTasks]
    wait_time = between(1, 3)