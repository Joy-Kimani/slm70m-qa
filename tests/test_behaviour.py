import pytest

# check what is generated when the model is promted twice
# after the test it turns out the output is not the same
def test_same_prompt_twice(client, record_property):
    body = {"prompt": "Once upon a time", "max_tokens": 30}
    first = client.post("/generate", json=body).json()["generated_text"]
    second = client.post("/generate", json=body).json()["generated_text"]

    record_property("outputs_identical", first == second)
    print(f"\noutputs identical: {first == second}\nfirst: {first!r}\nsecond: {second!r}")
    assert first.strip() != ""
    assert second.strip() != ""

@pytest.mark.slow
def test_long_prompt_shortens_output(client):
    # longest valid request; the free tier can be slow, so allow extra time for warm up
    short = client.post("/generate", json={"prompt": "Once upon a time", "max_tokens": 256}, timeout=180)
    long = client.post("/generate", json={"prompt": "a " * 150, "max_tokens": 256}, timeout=180)
    

    assert short.status_code == 200
    assert long.status_code == 200
    # characterization test, documents what the API does today
    assert len(long.json()["generated_text"]) < len(short.json()["generated_text"])