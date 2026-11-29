import sys
import time
import httpx

#hosted endpoint
BASE = "https://slm70m.onrender.com"
#default to 20 minutes if no arguments are passed
IDLE_MINUTES = float(sys.argv[1]) if len(sys.argv) > 1 else 20
#json payload for /generate endpoints
body = {"prompt": "Once upon a time", "max_tokens": 50}

#runs, logs timing or timeout results
def timed(label, fn):
    start = time.time()
    try:
        r = fn()
        print(f"{label}: status={r.status_code} time={time.time() - start:.1f}s")
    except httpx.ReadTimeout:
        print(f"{label}: TIMEOUT after {time.time() - start:.1f}s")

# logs a timeout message with elapsed time instaed of crashing the rest of the probe sequence
print(f"idling for {IDLE_MINUTES} min, started {time.strftime('%H:%M:%S')}")
time.sleep(IDLE_MINUTES * 60)
#logs the timestamp when the idle period finishes and probing begins
print(f"idle over, probing at {time.strftime('%H:%M:%S')}")

#creates a reusable HTTP client session with a 5-minute timeout, automatically closing connection pools when the block exits
with httpx.Client(timeout=300) as client:
    timed("1. health (first request)", lambda: client.get(f"{BASE}/health"))
    timed("2. generate (right after)", lambda: client.post(f"{BASE}/generate", json=body))
    timed("3. health (warm)", lambda: client.get(f"{BASE}/health"))
    timed("4. generate (warm)", lambda: client.post(f"{BASE}/generate", json=body))