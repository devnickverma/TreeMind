import requests
import sys
import os
import time

# Setup paths for DB access
script_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(script_dir)
project_dir = os.path.dirname(backend_dir)
sys.path.append(backend_dir)

from dotenv import load_dotenv
load_dotenv(os.path.join(project_dir, '.env'))

from app.db.session import SessionLocal
from app.models.node import Node

BASE_URL = "http://127.0.0.1:8001/api"

def fail(msg):
    print(f"[FAIL] {msg}")
    sys.exit(1)

def ok(msg):
    print(f"[OK] {msg}")

def test_phase_3_2():
    print("=== STARTING PHASE 3.2 TEST ===")
    
    # 1. Create a Project
    print("\n[1] Creating Test Project...")
    r = requests.post(f"{BASE_URL}/projects", json={"name": "Completion Test", "root_task": "Test completion"})
    if r.status_code != 200: fail(r.text)
    data = r.json()
    project_id = data["project_id"]
    root_id = data["root_node_id"]
    ok(f"Project {project_id} created with root {root_id}")

    # 2. Decompose Root (to get children)
    print("\n[2] Decomposing Root Node...")
    # This might fail if LLM is flaky, but we need children to test propagation
    # Or we can manually insert children if decomposition is unreliable?
    # Let's try decomposition first.
    r = requests.post(f"{BASE_URL}/nodes/{root_id}/decompose")
    if r.status_code == 200:
        plan = r.json()
        requests.post(f"{BASE_URL}/nodes/{root_id}/apply-decomposition", json={"nodes": plan["nodes"]})
        ok("Root node decomposed and children applied")
    else:
        print(f"[WARN] Decomposition failed ({r.status_code}), proceeding with single node completion test")

    # 3. Complete Root Node (or a Child if available)
    # If we have children, let's complete a child. If not, complete root.
    # Fetch tree to check
    r = requests.get(f"{BASE_URL}/projects/{project_id}/tree")
    tree = r.json()
    
    target_node_id = root_id
    if tree.get("children"):
        target_node_id = tree["children"][0]["id"]
        print(f"Targeting child node {target_node_id}")
    else:
        print(f"Targeting root node {target_node_id}")

    # 4. Add some chat history to generate summary from
    print("\n[3] Adding chat history...")
    requests.post(f"{BASE_URL}/chat/node/{target_node_id}", json={"message": "I have finished the initial research."})
    
    # 5. Complete Node
    print(f"\n[4] Completing Node {target_node_id}...")
    start_time = time.time()
    r = requests.post(f"{BASE_URL}/nodes/{target_node_id}/complete")
    if r.status_code != 200:
        fail(f"Completion failed: {r.text}")
    
    result = r.json()
    duration = time.time() - start_time
    
    if "summary" not in result:
        fail("Response missing 'summary'")
    
    print(f"Summary generated in {duration:.2f}s: {result['summary']}")
    ok("Node completed successfully via API")

    # 6. Verify Database State
    print("\n[5] Verifying DB State...")
    db = SessionLocal()
    try:
        node = db.query(Node).filter(Node.id == target_node_id).first()
        if node.status != "completed":
            fail(f"Node status is {node.status}, expected 'completed'")
        if not node.completed_at:
            fail("Node completed_at timestamp not set")
        if not node.summary:
            fail("Node summary not persisted in DB")
            
        ok("Database state verified")
        
    finally:
        db.close()

    print("\n=== PHASE 3.2 TEST PASSED ===")

if __name__ == "__main__":
    test_phase_3_2()
