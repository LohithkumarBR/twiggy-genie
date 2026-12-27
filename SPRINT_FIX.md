# Twiggy Genie backend and voice sprint

Apply on top of the earlier twiggy-genie-upgrade.zip. Commit your working version first, stop uvicorn, extract this ZIP in the project root. No new migrations needed. Your previously active previews need to be recreated because the confirmation snapshot now includes delivery estimates.

## Voice ordering

The prior browser SpeechRecognition implementation reported a network error. This patch replaces dictation with MediaRecorder, converts a short recording to mono 16 kHz PCM WAV, sends it to the authenticated FastAPI /api/genie/transcribe endpoint, and uses your existing Gemini key for transcription. The transcript is inserted into the composer, never sent or approved automatically. Text remains editable. Speech synthesis remains browser-based.

- Use localhost or HTTPS and allow microphone access.
- The backend reads GEMINI_API_KEY or GOOGLE_API_KEY from the environment; existing dotenv/config startup must load the key. Optional GENIE_VOICE_MODEL defaults to gemini-3.5-flash-lite (the previously working model).
- Click mic, speak, click again (automatically stops after 15s). Verify composer text.
- Audio goes to Gemini for processing; no application-side audio storage. Provider quotas and audio model availability still apply. The endpoint authenticates via the same get_user_profile MCP tool; it does not create orders.
- If voice fails, the visible message distinguishes authentication, permission, quota and provider issues. Do not hardcode an API key or print it.
- If using public deployment, protect API quotas (including the mandated eval token route) with suitable rate limiting; no production-scale anti-abuse system included.

## ETA and simulator

search_restaurants now accepts max_price, minimum/maximum spice, max_eta_minutes, diet/allergen filters and restaurant_name. get_menu returns distance_km, eta_minutes and eta_basis for each dish. Existing profiles are enforced. Saved coordinates take precedence, and profiles without coordinates use approximate city centres for the six dataset cities. Unknown cities use fixed fallback, explicitly labeled. Distances are Haversine estimates, not road routing. ETA = maximum prep + estimated travel at 20 km/h + 5 min handling. The actual order preview and placement use that same estimate.

The preview rejects closed and different-city restaurants; existing dietary/budget validation, confirmation lock, expiration and single-use logic remain. Existing direct high-value additional confirmation flag and Genie HITL are retained, not changed into a new protocol. A background task advances active orders every 10 seconds, in addition to existing read-time tracking. One Uvicorn worker is appropriate for the current in-memory Genie session store.

## Smoke tests

From repo root in activated venv:

```powershell
python -m unittest discover -s tests -p test_delivery_eta.py -v
```

Restart your current server command (normally uvicorn backend.app.main:app --reload). Go to /genie.

1. Sign in and test mic. Record "Something spicy and vegetarian under 300 rupees."
2. Ask "Order something spicy under 300 that arrives in 30 minutes, no peanuts, I'm vegetarian."
3. Inspect search/menu calls for max_price=300, min_spice_level=4, max_eta_minutes=30 and actual returned eta_minutes <= 30. If no safe result, agent should ask or explain, not fake a match.
4. Preview, decline, preview again and approve a new simulated order. Verify status and distance.
5. Run both the custom regression suite and the provided sample intents. The new usage SSE event is wired to the graph callback. Model/provider telemetry is not guaranteed; never claim an unknown cost is zero.

```powershell
python evaluations/run_sample_intents.py --ids 1 4 28
python evaluations/run_sample_intents.py --limit 30 --concurrency 2 --approve
```

## Deployment dependency fix

Your supplied requirements.txt was generated before adding LangGraph/Gemini, and includes Windows-only pywin32. Run from the working activated venv:

```powershell
python prepare_deploy_requirements.py
```

Review the generated file. Use Python 3.12 for deployment. Typical start command (hosting environment provides PORT):
```bash
uvicorn backend.app.main:app --host 0.0.0.0 --port "$PORT"
```
For your cloud database, configure your existing DATABASE_URL and other required environment variables in the hosting dashboard, apply alembic upgrade head and run your idempotent seed_database.py once. Set the MCP client URL to the actual deployed Streamable HTTP endpoint; never commit secrets. Verify remote /health and remote MCP initialization with a fresh eval token. Your existing auth and MCP mount configuration was preserved; the exact remote URL must be tested.

## Verification status

Python and frontend JavaScript syntax, plus delivery unit tests, were checked in the packaging workspace. The complete server, PostgreSQL, authenticated MCP client, microphone and paid Gemini API must be tested on your system. The uploaded files are not a full repo; no deployment was performed. Do not overwrite your working LangGraph graph, tools, or migrations except the files in this package.
