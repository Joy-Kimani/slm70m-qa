import os
import pytest
import httpx

BASE_URL = os.getenv("API_URL", "https://slm70m.onrender.com")


@pytest.fixture(scope="session")
def client():
    # long timeout because the free tier can be slow after sitting idle
    with httpx.Client(base_url=BASE_URL, timeout=60.0) as c:
        yield c