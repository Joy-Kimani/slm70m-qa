import pytest

PROMPT = "Once upon a time"


def generate(client, **body):
    return client.post("/generate", json=body, timeout=120)


def collect_outputs(client, runs, **extra):
    """Send the same request `runs` times and return the generated texts."""
    outputs = []
    for _ in range(runs):
        response = generate(client, prompt=PROMPT, max_tokens=16, **extra)
        assert response.status_code == 200, f"{response.status_code}: {response.text[:200]}"
        text = response.json()["generated_text"]
        assert isinstance(text, str) and text.strip() != ""
        outputs.append(text)
    return outputs


def test_repeated_calls_all_succeed(client):
    """Repeating an identical request must never break the server, whatever the text is."""
    collect_outputs(client, runs=4)


@pytest.mark.slow
def test_output_varies_between_identical_requests(client):
    """Characterization: the API is NOT deterministic today.

    If this ever fails, the service has started returning identical text, probably
    because a seed or greedy decoding was added. That is good news: update this test
    and the 'No client control over sampling' finding in the README.
    """
    outputs = collect_outputs(client, runs=8)
    distinct = len(set(outputs))
    assert distinct > 1, f"All {len(outputs)} outputs were identical: {outputs[0]!r}"


@pytest.mark.slow
@pytest.mark.parametrize(
    "extra",
    [{"seed": 42}, {"temperature": 0}, {"seed": 42, "temperature": 0}],
    ids=["seed", "temperature_zero", "seed_and_temperature_zero"],
)
def test_sampling_fields_do_not_make_output_deterministic(client, extra):
    """Characterization: seed and temperature are silently ignored, so they give the
    client no control. The request must still succeed (extra fields are not an error)."""
    outputs = collect_outputs(client, runs=6, **extra)
    distinct = len(set(outputs))
    assert distinct > 1, (
        f"Output was identical across {len(outputs)} runs with {extra}; "
        "the field may now be honoured, so review this test."
    )