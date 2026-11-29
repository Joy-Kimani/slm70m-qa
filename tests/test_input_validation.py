import pytest

#edge cases tosee how the model will respond
@pytest.mark.parametrize("payload", [
    {"prompt": ""},                               # below minLength
    {"prompt": "a" * 301},                        # above maxLength
    {"max_tokens": 20},                           # prompt missing
    {"prompt": 123},                              # wrong type
    {"prompt": None},                             # null
    {"prompt": "Once upon a time", "max_tokens": 0},      #test a lower bound constraint
    {"prompt": "Once upon a time", "max_tokens": 257},    #test an upper bound constraint
    {"prompt": "Once upon a time", "max_tokens": -5},     #pass a negative integer
    {"prompt": "Once upon a time", "max_tokens": "ten"},  #pass a strng
    {"prompt": "Once upon a time", "max_tokens": 1.5},    #pass a float
])

#accepts the above edge cases to client and payload injected by the above text decorator
def test_generate_rejects_invalid_payload(client, payload):
    response = client.post("/generate", json=payload)
    assert response.status_code == 422

#verify handling of broken JSON syntax rather than valid JSON with invalid field values.
def test_generate_rejects_malformed_json(client):
    response = client.post(
        "/generate",
        content="{not valid json",
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422

#checking the structure of the validation error response body
def test_validation_error_has_detail_list(client):
    response = client.post("/generate", json={"prompt": ""})
    body = response.json()
    assert isinstance(body["detail"], list)
    assert len(body["detail"]) >= 1