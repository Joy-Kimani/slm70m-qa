def test_docs_page_is_up(client):
    response = client.get("/docs")
    assert response.status_code == 200