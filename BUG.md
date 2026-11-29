
# Bug Reports

| ID | Title | Severity | Status |
|---|---|---|---|
| BUG-001 | Wake-up delay after 20+ min idle | Medium | Confirmed (one observation per condition) |
| BUG-002 | Unexplained slow requests and timeout | Medium | Open, cause unknown |
| BUG-003 | Shorter output for long prompts, no completion indicator | Medium | Behaviour confirmed, cause unverified |
| BUG-004 | No client sampling control; unknown fields ignored | Low | Confirmed, sampling config not yet inspected |
| BUG-005 | Empty OpenAPI success schemas | Low | Confirmed |

---

# BUG-001: Wake-up delay after 20+ minutes of inactivity

- **Severity:** Medium — clients with a 10-second timeout may fail or time out on the first request following an idle period.
- **Status:** Confirmed (one observation per condition).
- **Endpoint:** GET /health; POST /generate
- **Steps to reproduce:**
  1. Send no other requests to the service during the test.
  2. Run `python explore/idle_probe.py 20`. The script waits 20 minutes, then times four calls in this order: `/health`, `/generate`, `/health`, `/generate`.
  3. Record the four timings.
- **Expected:** Request latency remains within the normal operating range, or the API communicates that a cold-start delay may occur after inactivity.
- **Actual:** Following 20 minutes of inactivity, the first `/health` request took approximately 13 seconds and the first `/generate` request took approximately 10 seconds. The 10-minute control did not exhibit the same latency penalty.
- **Evidence:**
  - 20-minute idle test — 28 November 2026, started at 11:44:40:
    - First `/health`: ~13 s
    - First `/generate`: ~10 s
    - Warm `/health`: ~0.4 s
    - Warm `/generate`: ~3.7 s
  - 10-minute idle control — 28 November 2026, started at 12:06:35:
    - `/health`: ~1.4 s
    - `/generate`: ~3.1 s
    - No comparable wake-up latency penalty observed.
  - HTTP status codes: 200 in all recorded runs.
  - Reproduction script: `explore/idle_probe.py`
  - Root cause: Consistent with hosting instance wake-up/cold-start behavior following inactivity. The 20-minute versus 10-minute comparison supports the idle-duration correlation, but does not independently establish the underlying infrastructure mechanism.
- **Next steps:**
  - Read Render's documentation on Free web services and verify the documented spin-down threshold.
  - Repeat the 20-minute idle test to check whether the result is reproducible.

---

# BUG-002: Unexplained slow generation requests and timeout

- **Severity:** Medium — unusually slow generation requests may exceed client timeouts and result in failed or abandoned requests.
- **Status:** Open, cause unknown.
- **Endpoint:** POST /generate
- **Steps to reproduce:**
  1. Run `explore/context_probe.py` using the `"a " * 150` prompt with `max_tokens=20` and `max_tokens=256`.
  2. Run `explore/latency_probe.py` using the `"a " * 150` prompt and `max_tokens=256`.
  3. Run the relevant tests in `tests/test_behaviour.py`.
  4. Record request duration, HTTP status, and whether a response was received.
  5. Repeat requests using identical input parameters to compare latency variability.
  6. Review Render service logs around the relevant request timestamps.
- **Expected:** Comparable requests under similar runtime conditions should exhibit reasonably predictable latency.
- **Actual:** Several generation requests exhibited unusually high latency. Identical request parameters also produced substantially different response times, indicating that prompt length and generation limit alone do not explain the observed latency variability.
- **Evidence:**
  - Slow requests:
    - ~32.7 s — prompt: `"a " * 150`, `max_tokens=20`.
    - ~40.3 s — prompt: `"a" * 300`, `max_tokens=20` (`test_longest_allowed_prompt`).
    - ~84.7 s — prompt: `"a " * 150`, `max_tokens=256`.
    - ~60 s — long-prompt request with `max_tokens=256` in `test_behaviour.py`; request terminated with `ReadTimeout` and no HTTP response.
    - 114.00 s — total duration of `test_behaviour.py` when run with `timeout=180`. The two 256-token requests took approximately 110 seconds combined, derived from the total test duration rather than timed individually.
  - Same-request latency comparisons:
    - Context probe: ~6.5 s for the same `"a " * 150` prompt with `max_tokens=256`.
    - Latency probe: ~6.9 s, ~7.1 s, ~7.3 s, and ~7.7 s for the same request.
    - The latency probe's first run was the 84.7-second outlier, followed by four faster runs.
    - `test_same_prompt_twice` takes approximately 4 seconds when run alone.
  - HTTP status codes: 200 for requests that received a response. The `ReadTimeout` produced no HTTP response.
  - Root cause: Unknown. The same request configuration produced both normal and unusually slow results. Prompt length alone does not explain the variability. Infrastructure, runtime, or inference-related factors remain possible but unconfirmed.
- **Next steps:**
  - Repeat the 20-minute idle test starting with the long 256-token request.
  - Verify the actual timestamp of the 84.7-second probe run from terminal history or test output before searching Render logs.
  - Compare Render logs for the slow requests and their faster same-request controls.

---

# BUG-003: Output is much shorter for long prompts, with no completion indicator

- **Severity:** Medium — clients cannot determine whether a short response is complete or stopped because of a context or generation limit.
- **Status:** Behaviour confirmed, cause unverified.
- **Endpoint:** POST /generate
- **Steps to reproduce:**
  1. Submit the prompt `"Once upon a time"` with `max_tokens=256`.
  2. Record the returned `generated_text` character count.
  3. Submit the prompt `"a " * 150` with `max_tokens=256`.
  4. Record the returned character count.
  5. Repeat the long-prompt request and compare the returned output lengths.
  6. Inspect the response body for completion metadata or a termination reason.
- **Expected:** The API should provide sufficient information for clients to distinguish a completed generation from one that stopped because of a context or generation limit.
- **Actual:** The short prompt returned substantially more text than the longer prompt when the same `max_tokens=256` setting was used. The response body contains only `generated_text`, with no completion indicator or termination reason.
- **Evidence:**
  - Short prompt (`"Once upon a time"`) with `max_tokens=256`: 954 characters returned (observed once).
  - Long prompt (`"a " * 150`) with `max_tokens=256`:
    - Initial probe: 392 characters.
    - Repeated runs: 425, 409, 407, 377, and 393 characters.
  - Contract test confirms response keys are exactly `["generated_text"]`.
  - Root cause: Not yet confirmed. A likely explanation is that prompt tokens consume part of the model's context window, leaving less capacity for generated tokens.
  - Rough estimate supporting the hypothesis:
    - 954 characters / 256 tokens ≈ 3.7 characters per token.
    - Assuming the long prompt consumes approximately 150 tokens, 256 − 150 = 106 tokens remain for generation.
    - 106 × 3.7 ≈ 392 characters.
    - This is consistent with the observed 377–425 character range.
    - The 150-token prompt length is an assumption and has not yet been verified using the model's tokenizer.
- **Next steps:**
  - Tokenize both prompts using the model's own tokenizer.
  - Inspect the model's context-window configuration and generation stopping conditions.
  - Verify whether the inference library exposes a completion or termination reason.
  - Add completion metadata to the response if supported.

---

# BUG-004: No client control over sampling; unknown request fields silently ignored

- **Severity:** Low — clients may incorrectly assume unsupported generation parameters are applied, resulting in unexpected output behavior.
- **Status:** Confirmed, sampling config not yet inspected.
- **Endpoint:** POST /generate
- **Steps to reproduce:**
  1. Submit a generation request with a valid `prompt` and `max_tokens`.
  2. Include an additional `temperature` field in the request body.
  3. Observe the API response and HTTP status code.
  4. Submit the same prompt twice without changing the supported request parameters.
  5. Compare the generated outputs.
- **Expected:** Unsupported request parameters should either be rejected with a validation error or explicitly documented as ignored. Clients should have a documented way to control sampling if sampling controls are supported.
- **Actual:** The API accepts requests containing unknown fields such as `temperature` without returning a validation error. The field is silently ignored. The request schema exposes only `prompt` and `max_tokens`, so clients have no documented sampling control. Outputs from identical requests have been observed to differ.
- **Evidence:**
  - `GenerateRequest` schema contains `prompt` and `max_tokens`; no `temperature` field is defined.
  - `test_extra_fields_are_ignored` returns HTTP 200 when an additional field is submitted.
  - In two separate runs of `test_same_prompt_twice`, two identical requests returned different text each time.
  - HTTP status code for the extra-field test: 200.
  - Root cause: FastAPI/Pydantic request validation currently permits the submitted extra field to be ignored rather than rejected. Whether sampling behavior is hardcoded or inherited from the inference library defaults has not yet been verified.
- **Next steps:**
  - Inspect `app/inference.py` and identify the sampling arguments passed to `llama-cpp-python`.
  - Decide whether unknown request fields should be rejected or ignored explicitly.
  - If client sampling control is desired, expose supported sampling parameters in the request schema and pass them through to inference.

---

# BUG-005: OpenAPI response schemas are empty for successful responses

- **Severity:** Low — API consumers cannot inspect successful response structures through the OpenAPI specification, limiting documentation and client-generation usability.
- **Status:** Confirmed.
- **Endpoint:** GET /; GET /health; POST /generate
- **Steps to reproduce:**
  1. Open the deployed API's OpenAPI specification.
  2. Inspect the 200 response definitions for `/`, `/health`, and `/generate`.
  3. Inspect the response schema for each endpoint.
  4. Inspect the 422 validation response for `/generate`.
- **Expected:** Successful responses should have defined schemas describing their response bodies and fields.
- **Actual:** The 200 response schemas for `/`, `/health`, and `/generate` are empty (`"schema": {}`). The 422 validation response references `HTTPValidationError`, showing that validation error schemas are defined while successful response schemas are not.
- **Evidence:**
  - `GET /` → 200 response → `"schema": {}`
  - `GET /health` → 200 response → `"schema": {}`
  - `POST /generate` → 200 response → `"schema": {}`
  - 422 validation response references `HTTPValidationError`.
  - Root cause: Successful response models or explicit response schema definitions are missing from the endpoint declarations.
- **Next steps:**
  - Define response models for the root, health-check, and generation endpoints.
  - Reference the models in the FastAPI endpoint declarations.
  - Regenerate the OpenAPI specification and verify the successful response schemas.
