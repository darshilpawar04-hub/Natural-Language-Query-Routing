"""Integration test script: starts server, queries API and static endpoints, and stops server."""
from pathlib import Path
import socket
import subprocess
import time
import json
import urllib.request
import urllib.error
import sys

BASE_DIR = Path(__file__).resolve().parent.parent


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_for_server(url: str, timeout_s: float = 15.0):
    deadline = time.time() + timeout_s
    last_err = None
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as res:
                return res.read().decode("utf-8")
        except Exception as err:
            last_err = err
            time.sleep(0.5)
    raise RuntimeError(f"Server did not become ready within {timeout_s}s: {last_err}")


def run_test():
    port = find_free_port()
    base_url = f"http://127.0.0.1:{port}"
    print(f"Starting FastAPI server in background on {base_url}...")
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=str(BASE_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    try:
        # 1. Wait for readiness and test GET /api/config
        print("\n[1] Testing GET /api/config...")
        config_body = wait_for_server(f"{base_url}/api/config")
        config_data = json.loads(config_body)
        print(f"Status 200 OK. Categories: {config_data['categories']}")
        print(f"Confidence threshold: {config_data['confidence_threshold']}")

        # 2. Test POST /api/process (Billing typo test)
        print("\n[2] Testing POST /api/process with typo input...")
        test_payload = {
            "message": "my paymnet failed at chekout and i cant recieve my refund for invioce 1024"
        }
        data = json.dumps(test_payload).encode("utf-8")
        req = urllib.request.Request(
            f"{base_url}/api/process",
            data=data,
            headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=5) as res:
            result = json.loads(res.read().decode("utf-8"))

        assert "step_7_llm_draft" not in result, "LLM output should be removed"
        assert "step_7_response" in result and result["step_7_response"]["generated_response"], "Template response should be generated"
        print("--- Pipeline Execution Output ---")
        print(f"Raw Input:           {result['step_1_clean']['raw_input']}")
        print(f"Corrected Text:      {result['step_2_spelling']['corrected_text']}")
        print(f"Critical Query:      {result['step_4_clauses']['critical_query']}")
        print(f"Predicted Category:  {result['step_5_classification']['predicted_category']} ({result['step_5_classification']['confidence_percentage']})")
        print(f"Target Department:   {result['step_6_routing']['target_department']}")
        print(f"Routing Status:      {result['step_6_routing']['route_status']}")
        print(f"Ticket Reference:    {result['step_7_response']['ticket_reference']}")
        print(f"Processing Time:     {result['metadata']['processing_time_ms']} ms")

        # 3. Test HTML, CSS, JS, and Metrics endpoints
        print("\n[3] Testing GET /, /style.css, /app.js, /api/metrics...")
        for path in ["/", "/style.css", "/app.js", "/api/metrics"]:
            with urllib.request.urlopen(f"{base_url}{path}", timeout=5) as res:
                body = res.read().decode("utf-8")
                assert res.status == 200 and len(body) > 0, f"Unexpected response for {path}"
                print(f"  GET {path} -> 200 OK ({len(body)} bytes)")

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
