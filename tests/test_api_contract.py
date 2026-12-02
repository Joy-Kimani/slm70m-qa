import pytest

@pytest.mark.slow
#check the root endpoint
def test_root_returns_200_json(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "application/json" in response.headers["content-type"]

# verifying the /health-check endpoint
def test_health_returns_200_json(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert "application/json" in response.headers["content-type"]

# test for nonexistent paths
def test_unknown_route_returns_404(client):
    response = client.get("/does-not-exist")
    assert response.status_code == 404

# test verifying that /generate only accepts non-GET methods
def test_generate_rejects_get(client):
    response = client.get("/generate")
    assert response.status_code == 405

# test verifying /health rejects POST requests
def test_health_rejects_post(client):
    response = client.post("/health")
    assert response.status_code == 405

# test checking what happens when /generate is called without a request body
def test_generate_without_body_returns_422(client):
    response = client.post("/generate")
    assert response.status_code == 422
    
# test checking the exact payload returned by "/"
def test_root_body(client):
    body = client.get("/").json()
    assert body == {"name": "TinyStories 70M", "status": "online"}

# test checking the exact payload returned by "/health"
def test_health_body(client):
    body = client.get("/health").json()
    assert body == {"status": "healthy"}