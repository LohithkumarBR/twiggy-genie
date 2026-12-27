# Twiggy Genie — final sprint upgrade

This is a patch for your existing project, not a standalone app. Back up or commit your current working files first. Extract the ZIP into the repository root (the directory that contains backend, frontend, evaluations, dataset). No Docker or new database migrations required for this patch.

## Files

- frontend/index.html — upgraded original UI, account login/signup/demo, existing token, address management, voice dictation (en-IN), spoken replies, time-based suggestion, order history polling.
- backend/app/agent/nodes.py — grounded response fallback for empty model responses, Hinglish support and clarification guidance. Existing graph, MCP tools, confirmation and cancellation flows remain unchanged.
- backend/app/agent/usage.py — token telemetry helper.
- evaluations/run_sample_intents.py — actual assignment intents runner, independent of your previous custom regression runner.

Verify which path serves your current index.html before replacing it. The signup/login/profile/address endpoint assumptions are POST /api/auth/signup, POST /api/auth/login, GET /api/auth/profile and PUT /api/auth/address (address, latitude, longitude). If your existing OpenAPI schema differs, match those existing route names and field names in the frontend. Do not create duplicate auth endpoints.

## Smoke test

Restart your existing FastAPI command. Open the existing frontend URL (served by FastAPI, not file://).

1. Sign up with a unique email, then verify address saving and log out/log in. Existing-token and demo modes are still available.
2. Ask: "Mujhe 300 rupaye ke andar vegetarian dinner chahiye, peanut nahi." Check the actual cart constraints and that it doesn't place an order without the confirmation card.
3. Click the mic, grant permission, speak, review the transcribed message, and send manually. Browser speech capabilities depend on browser/vendor and microphone permissions. The frontend never auto-submits or auto-confirms an order.
4. Enable spoken replies. A browser that supports speech synthesis reads the assistant's response aloud; speech is optional. For deployment use HTTPS (localhost is normally treated as secure).
5. Decline a preview, then explicitly confirm a new one. Check the live cart and order history. Order history refresh is polling, not SSE push.

## Collect actual token usage

In your existing backend/app/services/genie_service.py (or the module defining the SSE stream), import:

```python
from backend.app.agent.usage import UsageTracker
```

At the start of each independent chat/confirmation stream, instantiate:

```python
usage = UsageTracker()
```

Pass it to the existing graph.astream call, preserving the existing thread ID, recursion limit and other config. Example if your existing config is session.config:

```python
config={**session.config, "callbacks": [*(session.config.get("callbacks") or []), usage]}
```

Use the existing SSE event formatter (exact helper name may differ) to emit a usage event immediately before the normal done event, including on a human-approval interrupt:

```python
yield create_sse_event("usage", usage.snapshot())
```

The callback reads AIMessage.usage_metadata, so missing provider telemetry remains unknown. No prompt text or secrets are collected. Do not change confirmation logic or the graph's thread ID. These are integration instructions rather than an overwrite because your service file was not uploaded.

## Actual dataset evaluation

Keep the original evaluations/run_evaluation.py and its 29/30 baseline. The new runner uses dataset/twiggy_genie_v1/intents.json, dishes.json and restaurants.json; creates a new user and session for each case; calls the real agent through SSE; examines the underlying cart/order state and verifies catalogue constraints. Requires httpx (already used by the current project).

Run a short check:

```powershell
python evaluations/run_sample_intents.py --ids 1 4 28
```

Then run at least 25 of the provided intents, ideally 30 with approval of safe simulated orders (not real payments):

```powershell
python evaluations/run_sample_intents.py --limit 30 --concurrency 2 --approve
```

If hitting Gemini rate limits, reduce concurrency to 1. Use --base-url if the local API uses a different port. The runner writes incremental CSV/JSON reports under evaluations/results/sample_intents/; selected-case output lives in a separate subfolder. Default invocation declines every preview; --approve only approves a valid normal-value preview without detected violations. High-value test first approval is followed by a check for a second approval, then decline.

After usage event is connected, pass your provider's verified current input/output prices per million tokens through --input-usd-per-million and --output-usd-per-million. The runner reports estimates only if all test cases expose complete token metadata and prices are supplied. Do not use zero to represent a missing cost; document pricing assumptions, and provider billing differences for cached/reasoning tokens.

Expected caveats:
- The fifth supplied test has a ₹400 hard budget but expects an order above ₹2,000. Do not weaken a hard budget to force a pass. Test a separate authorized higher budget scenario and explain the fixture conflict.
- Case 6 names a restaurant that may not match the catalogue; inspect the data and run a separate direct injection test against a known injected restaurant.
- Case 1 requires proof of a <=30-minute ETA. If menu ETA isn't exposed, its check will correctly fail until the discovery tools are updated.
- The scorer uses automatic checks plus heuristics for clarification/refusal; review these cases manually. It counts visible agent-requested calls, not all internal profile/guardrail calls. A zero detected violation rate is not proof of full safety.
- The supplied test cases are one message each. Keep separate multi-turn and direct MCP guardrail regression tests.

## Remaining work for a valid submission

1. Check dish-level distance ETA and filters in search_restaurants/get_menu. Validate in the commerce service, not just prompts.
2. Verify direct MCP confirmation ownership, expiry, single use/cart mutation, high-value second confirmation and per-user isolation. Verify that user allergen/diet safeguards cannot be bypassed through direct tools.
3. Confirm server lifecycle simulator works, deploy PostgreSQL and FastAPI, and test the public Streamable HTTP /mcp endpoint from an actual client.
4. Publish the README and ARCHITECTURE.md with honest results, run the known failing regression, and prepare a walkthrough.
5. Do not publish .env, passwords, JWT signing keys or LLM API keys.
