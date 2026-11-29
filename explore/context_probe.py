import time
import httpx

URL = "https://slm70m.onrender.com/generate"

#input lengths and generation limits
cases = [
    ("short prompt, 20 tokens", "Once upon a time", 20),
    ("short prompt, 256 tokens", "Once upon a time", 256),
    ("300-char prompt, 20 tokens", "a " * 150, 20),
    ("300-char prompt, 256 tokens", "a " * 150, 256),
]

for label, prompt, max_tokens in cases:
    start = time.time()
    r = httpx.post(URL, json={"prompt": prompt, "max_tokens": max_tokens}, timeout=120)
    elapsed = time.time() - start
    text = r.json().get("generated_text", "") if r.status_code == 200 else r.text[:100]
    print(f"{label}: status={r.status_code} chars={len(text)} time={elapsed:.1f}s")