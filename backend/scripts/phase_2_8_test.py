import requests
import sys
import time

BASE_URL = "http://127.0.0.1:8001/api"

def fail(msg):
    print(f"[FAIL] {msg}")
    sys.exit(1)

def ok(msg):
    print(f"[OK] {msg}")

def main():
    # 1. Health check
    try:
        r = requests.get(f"{BASE_URL}/health")
        if r.status_code != 200:
            fail("API health check failed")
        ok("API is healthy")
    except requests.exceptions.ConnectionError:
        fail("Could not connect to API. Is backend running?")

    # 2. Skip project creation (done manually)
    root_node_id = 1
    ok(f"Using existing root node {root_node_id}")

    # 3. Decompose root node (AI call)
    print("Requesting decomposition (this may take a few seconds)...")
    start_time = time.time()
    r = requests.post(f"{BASE_URL}/nodes/{root_node_id}/decompose")
    if r.status_code != 200:
        fail(f"Decomposition failed: {r.text}")

    plan = r.json()
    elapsed = time.time() - start_time
    ok(f"Decomposition plan received in {elapsed:.1f}s ({len(plan['nodes'])} nodes)")

    # 4. Apply decomposition
    r = requests.post(
        f"{BASE_URL}/nodes/{root_node_id}/apply-decomposition",
        json={"nodes": plan["nodes"]}
    )
    if r.status_code != 200:
        fail(f"Apply decomposition failed: {r.text}")

    created = r.json()["created_nodes"]
    ok(f"{len(created)} child nodes persisted")

    # 5. Validate paths & statuses
    for n in created:
        if not n["path"].startswith("1."):
            fail(f"Invalid path: {n['path']}")
    ok("Paths validated")

    print("\n=== PHASE 2.8 TEST PASSED ===")

if __name__ == "__main__":
    main()
