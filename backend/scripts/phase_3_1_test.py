import requests
import sys
import os

# Setup paths for DB access
script_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(script_dir)
project_dir = os.path.dirname(backend_dir)
sys.path.append(backend_dir)

from dotenv import load_dotenv
load_dotenv(os.path.join(project_dir, '.env'))

from app.db.session import SessionLocal
from app.models.message import Message
from app.models.node import Node

BASE_URL = "http://127.0.0.1:8001/api"

def fail(msg):
    print(f"[FAIL] {msg}")
    sys.exit(1)

def ok(msg):
    print(f"[OK] {msg}")

def test_phase_3_1():
    print("=== STARTING PHASE 3.1 TEST ===")
    
    # 1. Create Project for Chat Test
    print("\n[1] Creating Chat Test Project...")
    payload = {
        "name": "Chat Verification Project",
        "root_task": "Verify Chat API"
    }
    r = requests.post(f"{BASE_URL}/projects", json=payload)
    if r.status_code != 200:
        fail(f"Create project failed: {r.text}")
    
    data = r.json()
    project_id = data["project_id"]
    root_node_id = data["root_node_id"]
    ok(f"Project created: {project_id}, Root Node: {root_node_id}")

    # 2. Test Project Chat
    print("\n[2] Testing Project Chat...")
    chat_payload = {"message": "Hello project, what is your goal?"}
    r = requests.post(f"{BASE_URL}/chat/project/{project_id}", json=chat_payload)
    if r.status_code != 200:
        fail(f"Project chat failed: {r.text}")
    
    response = r.json()
    if "response" not in response:
        fail("No response field in chat output")
    ok(f"Project chat response received: {response['response'][:50]}...")

    # 3. Test Node Chat
    print("\n[3] Testing Node Chat...")
    chat_payload = {"message": "Hello root node, are you pending?"}
    r = requests.post(f"{BASE_URL}/chat/node/{root_node_id}", json=chat_payload)
    if r.status_code != 200:
        fail(f"Node chat failed: {r.text}")
    
    response = r.json()
    ok(f"Node chat response received: {response['response'][:50]}...")

    # 4. Verify Persistence via DB
    print("\n[4] Verifying Message Persistence...")
    db = SessionLocal()
    try:
        # Check Project Chat Messages (user + assisstant)
        # We used root_node_id for project chat
        msgs = db.query(Message).filter(Message.node_id == root_node_id).all()
        # Should be at least 4 messages (2 from project chat, 2 from node chat)
        if len(msgs) < 4:
            fail(f"Expected at least 4 messages, found {len(msgs)}")
        
        # Verify metadata
        project_chats = [m for m in msgs if m.llm_metadata.get("chat_type") == "project"]
        node_chats = [m for m in msgs if m.llm_metadata.get("chat_type") == "node"]
        
        if len(project_chats) < 2:
            fail("Project chat messages not found with correct metadata")
        if len(node_chats) < 2:
            fail("Node chat messages not found with correct metadata")
            
        ok(f"Found {len(msgs)} persisted messages. Metadata verified.")
        
    finally:
        db.close()

    print("\n=== PHASE 3.1 TEST PASSED ===")

if __name__ == "__main__":
    test_phase_3_1()
