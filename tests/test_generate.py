import pytest

# default prompt string that will be reused across most tests
PROMPT = "Once upon a time"


def generate(client, **body):
    body.setdefault("prompt", PROMPT)
    return client.post("/generate", json=body)

# verify status, content type, JSON keys and non-empty string output.
def test_generate_response_shape(client):
    response = generate(client, max_tokens=20)
    assert response.status_code == 200
    assert "application/json" in response.headers["content-type"]
    body = response.json()
    assert list(body.keys()) == ["generated_text"]
    assert isinstance(body["generated_text"], str)
    assert body["generated_text"].strip() != ""

# check that omitting max_tokens uses a server-side default and succeeds
@pytest.mark.slow
def test_generate_uses_default_max_tokens(client):
    response = generate(client)
    assert response.status_code == 200
    assert response.json()["generated_text"].strip() != ""

# check that higher max_tokens generally yields a longer response than a small max_tokens
def test_max_tokens_limits_output_length(client):
    short = generate(client, max_tokens=5).json()["generated_text"]
    long = generate(client, max_tokens=100).json()["generated_text"]
    assert len(short) < len(long)

@pytest.mark.slow
@pytest.mark.parametrize("max_tokens", [1, 256])
# boundary test
def test_max_tokens_boundaries(client, max_tokens):
    response = generate(client, max_tokens=max_tokens)
    assert response.status_code == 200

# maximum allowed 300-character prompt length
@pytest.mark.slow
def test_longest_allowed_prompt(client):
    response = generate(client, prompt="a" * 300, max_tokens=20)
    assert response.status_code == 200

# verify that unrecognized fields like temperature=0 do not cause a 422 error when extra fields are ignored by the schema
def test_extra_fields_are_ignored(client):
    response = generate(client, max_tokens=10, temperature=0)
    assert response.status_code == 200

# checks that spaces-only prompt does not trigger an unhandled server error.
def test_whitespace_only_prompt_does_not_crash(client):
    response = generate(client, prompt="   ", max_tokens=10)
    assert response.status_code < 500

# verify that non-ASCII inputs do not cause server errors.
@pytest.mark.parametrize("prompt", ["Mũthuri ũmwe", "Hello 👋 world", "naïve café"])
def test_non_ascii_prompt_does_not_crash(client, prompt):
    response = generate(client, prompt=prompt, max_tokens=10)
    assert response.status_code < 500

# verify that wrong spelling does not affect the generation endpoint.
@pytest.mark.parametrize("prompt", ["ocne upon a tiemp", "ONCE upon A time"])
def test_misspelled_prompt_does_not_crash(client, prompt):
    response = generate(client, prompt=prompt, max_tokens=10)
    assert response.status_code < 500