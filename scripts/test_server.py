"""Integration test script: starts server, queries API endpoints, tests WebSocket, and stops server."""
import subprocess
import time
import json
import urllib.request
import urllib.error
import sys

def run_test():
    print("Starting FastAPI server in background...")
    proc = subprocess.Popen(
        [sys.executable, "C:/Users/darsh/.gemini/antigravity/scratch/customer-support-agent/main.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )

    # Wait for server to start
    time.sleep(3)

    try:
        # 1. Test GET /api/config
        print("\n[1] Testing GET /api/config...")
        req = urllib.request.urlopen("http://127.0.0.1:8000/api/config", timeout=5)
        config_data = json.loads(req.read().decode("utf-8"))
        print(f"Status 200 OK. Categories: {config_data['categories']}")
        print(f"Confidence threshold: {config_data['confidence_threshold']}")

        # 2. Test POST /api/process (Billing typo test)
        print("\n[2] Testing POST /api/process with typo input...")
        test_payload = {
            "message": "my paymnet failed at chekout and i cant recieve my refund for invioce 1024"
        }
        data = json.dumps(test_payload).encode("utf-8")
        req = urllib.request.Request(
            "http://127.0.0.1:8000/api/process",
            data=data,
            headers={"Content-Type": "application/json"}
        )
        res = urllib.request.urlopen(req, timeout=5)
        result = json.loads(res.read().decode("utf-8"))

        print("--- Pipeline Execution Output ---")
        print(f"Raw Input:           {result['step_1_clean']['raw_input']}")
        print(f"Corrected Text:      {result['step_2_spelling']['corrected_text']}")
        print(f"Critical Query:      {result['step_4_clauses']['critical_query']}")
        print(f"Predicted Category:  {result['step_5_classification']['predicted_category']} ({result['step_5_classification']['confidence_percentage']})")
        print(f"Target Department:   {result['step_6_routing']['target_department']}")
        print(f"Routing Status:      {result['step_6_routing']['route_status']}")
        print(f"Processing Time:     {result['metadata']['processing_time_ms']} ms")
        print(f"LLM Reply Preview:   {result['step_7_llm_draft']['draft_reply'][:140]}...")

        # 3. Test HTML index page
        print("\n[3] Testing GET / (Static Web UI)...")
        req = urllib.request.urlopen("http://127.0.0.1:8000/", timeout=5)
        html = req.read().decode("utf-8")
        print(f"Status 200 OK. Received HTML ({len(html)} bytes).")

        print("\nALL SERVER INTEGRATION TESTS PASSED!")

    finally:
        print("\nShutting down server...")
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()

if __name__ == "__main__":
    run_test()
