import time
import httpx

#endpoint url
URL = "https://slm70m.onrender.com/generate"
body = {"prompt": "a " * 150, "max_tokens": 256}


for i in range(5):
    # captures the start time
    start = time.time()
    try:
        # sends a request with a 3min timeout
        r = httpx.post(URL, json=body, timeout=180)
        print(f"run {i+1}: status={r.status_code} chars={len(r.json()['generated_text'])} time={time.time()-start:.1f}s")
    except httpx.ReadTimeout:
        print(f"run {i+1}: TIMEOUT after {time.time()-start:.1f}s")