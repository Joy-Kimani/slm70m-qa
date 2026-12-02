import os
import pytest
import httpx
import time


# Point the tests at a local or hosted server, e.g.
#   API_URL=http://localhost:8000 python -m pytest
BASE_URL = os.getenv("API_URL", "https://slm70m.onrender.com")

# How long to wait for the server to wake up / load the model
READY_TIMEOUT = int(os.getenv("API_READY_TIMEOUT", "300"))


def wait_until_ready(client):
    """Poll /health until the server answers 200, then send one tiny
    generate request so the model is warm before the real tests start."""
    deadline = time.time() + READY_TIMEOUT
    last_error = None

    while time.time() < deadline:
        try:
            response = client.get("/health")
            if response.status_code == 200:
                break
        except httpx.HTTPError as error:
            last_error = error
        time.sleep(3)
    else:
        pytest.exit(
            f"Server at {BASE_URL} not ready after {READY_TIMEOUT}s "
            f"(last error: {last_error})",
            returncode=1,
        )

    # Warm-up request (result ignored)
    try:
        client.post("/generate", json={"prompt": "Once", "max_tokens": 1}, timeout=180)
    except httpx.HTTPError:
        pass


@pytest.fixture(scope="session")
def client():
    with httpx.Client(base_url=BASE_URL, timeout=60) as c:
        wait_until_ready(c)
        yield c