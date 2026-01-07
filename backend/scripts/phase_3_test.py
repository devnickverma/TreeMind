import requests
import sys

BASE_URL = "http://127.0.0.1:8001/api"  # Using 8001 as established in previous tests

def fail(msg):
    print(f"[FAIL] {msg}")
    sys.exit(1)

def ok(msg):
    print(f"[OK] {msg}")

def test_phase_3():
    print("=== STARTING PHASE 3 TEST ===")

    # 1. Create Project
    print("\n[1] Testing Project Creation...")
    payload = {
        "name": "Phase 3 Verification Project",
        "root_task": "Verify Project API Implementation"
    }
    r = requests.post(f"{BASE_URL}/projects", json=payload)
    if r.status_code != 200:
        fail(f"Create project failed: {r.text}")
    
    data = r.json()
    if "project_id" not in data or "root_node_id" not in data:
        fail("Response missing required IDs")
    
    project_id = data["project_id"]
    root_node_id = data["root_node_id"]
    ok(f"Project created with ID {project_id}, Root Node {root_node_id}")

    # 2. List Projects
    print("\n[2] Testing List Projects...")
    r = requests.get(f"{BASE_URL}/projects")
    if r.status_code != 200:
        fail(f"List projects failed: {r.text}")
    
    projects = r.json()
    if not isinstance(projects, list):
        fail("List projects did not return a list")
    
    found = False
    for p in projects:
        if p["id"] == project_id:
            found = True
            if p["total_nodes"] != 1:
                fail(f"Expected 1 node, got {p['total_nodes']}")
            break
    
    if not found:
        fail(f"Newly created project {project_id} not found in list")
    ok("Project found in list with correct metadata")

    # 3. Get Project Details
    print("\n[3] Testing Get Project Details...")
    r = requests.get(f"{BASE_URL}/projects/{project_id}")
    if r.status_code != 200:
        fail(f"Get project details failed: {r.text}")
    
    details = r.json()
    if details["name"] != payload["name"] or details["root_task"] != payload["root_task"]:
        fail("Project details mismatch")
    ok("Project details verified")

    # 4. Get Project Tree
    print("\n[4] Testing Get Project Tree...")
    r = requests.get(f"{BASE_URL}/projects/{project_id}/tree")
    if r.status_code != 200:
        fail(f"Get tree failed: {r.text}")
    
    tree = r.json()
    # Validate root structure
    if tree["id"] != root_node_id:
        fail(f"Tree root ID mismatch. Expected {root_node_id}, got {tree['id']}")
    if tree["children"] != []:
        fail("New project tree should have no children")
    ok("Empty tree structure verified")

    # 5. Populate and Verify Complex Tree (Optional but good sanity check)
    print("\n[5] Populating tree with decomposition (Integration Check)...")
    # Quick decomposition call to add children
    r = requests.post(f"{BASE_URL}/nodes/{root_node_id}/decompose")
    if r.status_code == 200:
        plan = r.json()
        requests.post(
            f"{BASE_URL}/nodes/{root_node_id}/apply-decomposition",
            json={"nodes": plan["nodes"]}
        )
        # Fetch tree again
        r = requests.get(f"{BASE_URL}/projects/{project_id}/tree")
        tree = r.json()
        if len(tree["children"]) == 0:
            fail("Tree children not updated after Apply Decomposition")
        ok(f"Tree updated correctly. Root now has {len(tree['children'])} children.")
    else:
        print(f"[WARN] Skipping complex tree check due to decomposition failure (possibly LLM issue): {r.text}")

    print("\n=== PHASE 3 TEST PASSED ===")

if __name__ == "__main__":
    test_phase_3()
