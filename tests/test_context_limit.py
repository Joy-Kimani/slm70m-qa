import os

import pytest

# The API rejects prompts longer than this with a 422 (as tested in test_input_validation.py),
# so every prompt below stays inside the limit and actually reaches the model.
MAX_PROMPT_CHARS = int(os.getenv("MAX_PROMPT_CHARS", "300"))


def generate(client, **body):
    return client.post("/generate", json=body, timeout=120)


def assert_valid_200_response(response):
    body = response.json()
    assert "application/json" in response.headers["content-type"]
    assert set(body.keys()) == {"generated_text"}
    assert isinstance(body["generated_text"], str)
    assert body["generated_text"].strip() != ""


def repeat_to_length(text, length):
    return (text * (length // len(text) + 1))[:length]


# All of these are exactly MAX_PROMPT_CHARS characters, but they turn into very
# different numbers of tokens. That is the only way to push prompt + output past the
# model's context window while staying under the character limit.
DENSE_PROMPTS = {
    "plain_english": repeat_to_length("Once upon a time there was a little story. ", MAX_PROMPT_CHARS),
    "repeated_char": "a" * MAX_PROMPT_CHARS,
    "spaced_chars": repeat_to_length("a ", MAX_PROMPT_CHARS),
    "gikuyu_diacritics": repeat_to_length("Mũthuri ũmwe ", MAX_PROMPT_CHARS),
    "emoji": "😀" * MAX_PROMPT_CHARS,
}


def check_prompt(client, name, max_tokens):
    """Either a clean 200, or a clean 4xx. A 5xx means the server fell over."""
    response = generate(client, prompt=DENSE_PROMPTS[name], max_tokens=max_tokens)
    assert response.status_code < 500, (
        f"Server error {response.status_code} for prompt '{name}' "
        f"with max_tokens={max_tokens}: {response.text[:200]}"
    )
    if response.status_code == 200:
        assert_valid_200_response(response)


@pytest.mark.parametrize("name", DENSE_PROMPTS)
def test_dense_prompt_with_minimal_output(client, name):
    """Prompt alone: does it fit in the context window?"""
    check_prompt(client, name, max_tokens=1)


@pytest.mark.slow
@pytest.mark.parametrize("name", DENSE_PROMPTS)
def test_dense_prompt_with_max_output(client, name):
    """Prompt + the largest allowed output: does the total fit?"""
    check_prompt(client, name, max_tokens=256)