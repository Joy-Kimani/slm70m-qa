# slm70m-qa
![tests](https://github.com/Joy-Kimani/slm70m-qa/actions/workflows/tests.yml/badge.svg)

An automated and exploratory test suite for a small language model API deployed on a free cloud tier.

The API under test is a FastAPI service that serves a 70M-parameter TinyStories model (q4_0 GGUF) through `llama-cpp-python`. It is live at https://slm70m.onrender.com (source: [Joy-Kimani/slm70m](https://github.com/Joy-Kimani/slm70m)). This repository tests it from the outside, the way a client would.

## Key findings

All numbers come from runs against the live service on 28 November 2026. Full write-ups, with steps to reproduce and evidence are in [BUG.md](BUG.md).

| Finding | Evidence | Status |
|---|---|---|
| **Wake-up delay after idle.** After 20 minutes without traffic, the first request is slow. After 10 minutes it is not. | First `/health` took ~13 s, first `/generate` ~10 s. Warm: 0.4 s and 3.7 s. The 10-minute control showed no penalty (1.4 s and 3.1 s). | Observed once per condition |
| **Unexplained slow requests.** Some `/generate` calls take far longer than identical calls. | One request took 84.7 s, while the same request took 6.5 to 7.7 s on five other runs. Another request timed out at 60 s. | Open, cause unknown |
| **Much shorter output for long prompts, with no completion signal.** | `max_tokens=256` returned 954 characters for a short prompt and 377 to 425 characters for a 300-character prompt. The response contains only `generated_text`. | Behaviour confirmed, cause unverified (likely the 256-token context window) |
| **No client control over sampling.** Identical requests return different text, and unknown fields such as `temperature` are silently ignored. | Two runs of the same prompt produced different output each time. The request schema has only `prompt` and `max_tokens`. | Confirmed |
| **Empty response schemas in the OpenAPI spec.** | The 200 responses for `/`, `/health` and `/generate` all show `"schema": {}`. | Confirmed |

What the suite found to be solid: input validation. Every invalid payload I tried (empty or oversized prompt, missing field, wrong types, out-of-range or fractional `max_tokens`, malformed JSON, a JSON body sent as `text/plain`) was rejected with a clean 422 and never produced a 500.

## What is tested

The suite has 36 tests across five files:

| File | What it covers |
|---|---|
| `tests/conftest.py` | The shared `client` fixture. Before any test runs, it waits for `/health` to return 200 and sends one tiny warm-up request, so a sleeping free-tier server does not cause connection errors. |
| `tests/test_smoke.py` | The docs page loads. |
| `tests/test_api_contract.py` | Status codes, content types and bodies for `/` and `/health`; 404 for unknown routes; 405 for wrong methods; 422 for a missing body. |
| `tests/test_input_validation.py` | Ten invalid payloads (parametrized), malformed JSON, and the shape of the 422 error body. |
| `tests/test_generate.py` | Response shape, default `max_tokens`, `max_tokens` boundaries (1 and 256), the longest allowed prompt (300 characters), ignored extra fields, whitespace-only, non-ASCII and misspelled prompts. |
| `tests/test_behaviour.py` | Repeat-call behaviour (same prompt twice) and the context-limit characterization test. |

`postman/slm70m-qa.postman_collection.json` holds a Postman collection that checks the same endpoints with test scripts.

`explore/` holds the exploratory scripts used to gather the evidence in `BUG.md`:

| Script | Purpose |
|---|---|
| `context_probe.py` | Compares output length and latency for short and long prompts at different `max_tokens`. |
| `latency_probe.py` | Sends the same long request five times and prints each timing. |
| `idle_probe.py` | Waits for a given number of minutes, then times `/health` and `/generate` to measure wake-up delay. |

### Design notes

- **Tests assert properties, not exact text.** The model's output differs between identical requests and the API gives no way to fix a seed, so a test like `assert text == "..."` would fail at random. Tests check that the text is a non-empty string, that length scales with `max_tokens`, and so on.
- **Some tests are characterization tests.** `test_long_prompt_shortens_output` records what the API does today. It does not claim the behaviour is correct.
- **Some tests only check that the server does not crash** (status below 500), for example for whitespace-only prompts. I did not know the right behaviour in advance, so these tests only rule out failures.

## Running the tests

Requires Python 3.12 or later.

```bash
git clone <this-repo-url>
cd slm70m-qa
python -m venv .venv
source .venv/bin/activate        # fish: source .venv/bin/activate.fish
pip install -r requirements.txt
python -m pytest
```

Activate the virtual environment in every new terminal, or use `python -m pytest`, which always uses the active environment's Python.

The tests run against the live service by default, so there is no server to start. The `client` fixture in `tests/conftest.py` waits for `/health` to return 200 (up to `API_READY_TIMEOUT` seconds, default 300) and sends one warm-up request first. This handles the free tier waking from sleep.

### Quick runs and slow tests

Tests that generate long outputs (for example `max_tokens=256`) or use very long prompts are tagged `@pytest.mark.slow`. The marker is registered in `pytest.ini`. Any test file that uses it needs `import pytest` at the top.

```bash
python -m pytest                  # full suite, including slow tests
python -m pytest -m "not slow"    # quick check, skips tests marked slow
python -m pytest --durations=10   # show the 10 slowest tests
```

### Other options

To test a local copy of the API instead of the live service:

```bash
API_URL=http://localhost:8000 python -m pytest
```

To produce an HTML report:

```bash
python -m pytest --html=reports/report.html --self-contained-html
```

To run one exploratory script, for example the idle probe with a 20-minute wait:

```bash
python explore/idle_probe.py 20
```

Send no other requests to the service while an idle probe is running, or the idle clock resets.

## Known limitations

- The tests run against a live free-tier service, so timings vary a lot between runs. The full suite took between about 1.5 and 4 minutes in my runs, mostly because of the longer generation requests. The quick run (`-m "not slow"`) is much shorter.
- The shared HTTP client uses a 60-second timeout. `test_long_prompt_shortens_output` uses 180 seconds for its requests, because the 256-token requests sometimes exceed 60 seconds.
- Each idle-gap result was observed once. They have not been repeated.
- The characterization tests may fail intermittently because the model output length varies.

## Roadmap

1. **Stage 1 (this repository):** functional tests, validation tests, behaviour tests, a Postman collection and a bug report.
2. **Stage 2:** load testing, to see how the service behaves under concurrent requests with one worker thread.
3. **Stage 3:** CI. A GitHub Actions workflow (`.github/workflows/tests.yml`) runs the quick tests on each push and pull request. A scheduled run is still to do.

## Tech

Python, pytest, httpx, pytest-html, Postman, GitHub Actions.