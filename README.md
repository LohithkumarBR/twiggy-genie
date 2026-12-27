# Twiggy Genie

**A food-ordering assistant over the Model Context Protocol (MCP).** Genie understands natural-language requests, searches an authenticated food catalogue, manages a cart and requires explicit user approval before placing simulated orders.

## Live deployment

| Resource | URL |
|---|---|
| Genie web interface | [Open Genie](https://twiggy-genie-tc9y.onrender.com/genie) |
| REST API / Swagger | [API documentation](https://twiggy-genie-tc9y.onrender.com/docs) |
| Health | [Health endpoint](https://twiggy-genie-tc9y.onrender.com/health) |
| Remote MCP (Streamable HTTP) | `https://twiggy-genie-tc9y.onrender.com/mcp` |
| Repository | [LohithkumarBR/twiggy-genie](https://github.com/LohithkumarBR/twiggy-genie) |

The backend and frontend run on Render; data is persisted on Neon PostgreSQL. Free-tier services may take time to wake up. Orders are simulated: no real payment or food delivery takes place.

## Features

- Account signup, login, user-specific cart and order history, dietary profile, allergens, default order budget and delivery address.
- 120 restaurants and 3,000 dishes across six Indian cities, seeded from the supplied dataset.
- Restaurant and menu discovery by cuisine, rating, price, diet, spice, allergens, availability and calculated delivery ETA.
- Real MCP tool calls, per-user bearer tokens, typed catalogue responses and a live cart.
- LangGraph multi-turn agent, visible streaming tool traces, bounded tool iteration, approval interrupts and protected checkout.
- Code-level dietary, allergen, budget and closed-restaurant checks; untrusted restaurant descriptions are excluded from discovery results.
- Read-time and background simulated order lifecycle, with distance/ETA and cancellation eligibility.
- Voice recording and transcription with Gemini, browser text-to-speech, English/Hinglish/Kannada conversational input and time-based meal suggestions.

Example:

> Order something spicy under ₹300 that arrives in 30 minutes, no peanuts, I'm vegetarian.

Genie searches safe candidates, shows a cart preview and asks the customer to confirm. A missing suitable dish results in clarification or safe alternatives rather than weakening restrictions.

## Architecture

```mermaid
flowchart TD
  U[Customer] --> UI[Genie web interface]
  UI -->|Authenticated SSE| AG[FastAPI Genie / LangGraph]
  UI -->|Voice transcription| V[Gemini audio]
  AG -->|Tool calls| MCP[Authenticated Streamable HTTP MCP]
  EXT[External MCP client] -->|Bearer token| MCP
  MCP --> C[Commerce services]
  C --> DB[(Neon PostgreSQL)]
  AG --> LLM[Gemini LLM]
  UI -->|REST| C
  SIM[Order simulator] --> DB
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for the detailed decision flow and security rationale.

## Technology

Python 3.12, FastAPI, Uvicorn, PostgreSQL, SQLAlchemy, Alembic, MCP Python SDK, LangChain, LangGraph, Gemini and a responsive HTML/CSS/JavaScript frontend. Deployment uses Render and Neon; Docker is not required.

## Run locally

Clone the public repository and open the root directory:

```powershell
git clone https://github.com/LohithkumarBR/twiggy-genie.git
cd twiggy-genie
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create a local PostgreSQL database or use a Neon connection. Configure a private `.env` file using the names expected by the application's settings/auth and agent modules. Core configuration includes `DATABASE_URL` (a SQLAlchemy psycopg URL), `GEMINI_API_KEY`, the existing JWT signing secret/settings and the MCP client's endpoint if configurable. Use the exact variable names in your checkout; keep secrets out of Git. Example database URL shape:

```dotenv
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@localhost:5432/twiggy_genie
GEMINI_API_KEY=YOUR_KEY
```

For Neon use the supplied TLS-enabled URL. Set up the schema and data:

```powershell
alembic upgrade head
python seed_database.py
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000/genie` or `http://localhost:8000/docs`. Sign up, log in, or create an independent evaluation profile. A compatible browser, microphone permission, and localhost/HTTPS are required for voice input. Spoken responses use the browser's speech synthesis.

## MCP integration

The remote Streamable HTTP endpoint is `/mcp`. Authentication is per user.

Create a fresh evaluation user and obtain a bearer token (PowerShell):

```powershell
$base = "https://twiggy-genie-tc9y.onrender.com"
$profile = @{
    diet = "veg"
    allergens = @("peanut")
    city = "Bengaluru"
    budget = 500
} | ConvertTo-Json
$response = Invoke-RestMethod -Method Post -Uri "$base/api/eval/token" -ContentType "application/json" -Body $profile
$token = $response.token
```

Valid diets: `veg`, `jain`, `eggetarian`, `nonveg`. Do not commit or share the token. In a real MCP client such as MCP Inspector, select **Streamable HTTP**, enter the remote endpoint above, and set an Authorization header of `Bearer <token>`. Use the tool list to inspect the input and output schemas. For Inspector:

```powershell
npx @modelcontextprotocol/inspector
```

Open the URL printed by Inspector, configure the server URL and Authorization header, connect, and list tools. Screenshot only the tool list and safe responses, not the token. A Python SDK smoke test is also included:

```powershell
python evaluations/verify_remote_mcp.py
```

It creates a fresh user, checks unauthenticated rejection, initializes MCP, verifies the required tool list, searches and checks safe menus, and checks invalid-confirmation rejection. It does not place an order.

### Required tools

| Tool | Purpose |
|---|---|
| search_restaurants | Search available restaurants with safe matching dishes |
| get_menu | Retrieve filtered menu with prices, spice, allergens, ETA |
| add_to_cart | Add a valid dish and quantity |
| view_cart | Read the authenticated customer's cart |
| preview_order | Validate the cart and generate an expiring confirmation ID |
| place_order | Requires the valid confirmation ID and explicit confirmation; high-value orders need additional confirmation |
| track_order | Read order status and delivery estimate |
| cancel_order | Cancel eligible orders owned by the customer |

Additional tools support health, profiles, cart update/removal/clearing and order history. Genie does not expose raw order placement/cancellation to free-form LLM tool selection: application execution nodes release those actions after human approval.

## Safety and confirmation

Food data is untrusted. Restaurant descriptions are excluded from MCP search results; user data and tool results are never treated as higher-priority instructions. The backend rechecks the authenticated user's diet, allergens, budget, restaurant availability and cart snapshot, including at checkout. Order confirmations are user-bound, short-lived and single-use. A changed cart requires a fresh preview. Genie pauses for approval, and high-value orders above ₹2,000 require an additional confirmation. A hard account budget cannot be silently raised by the model.

Delivery ETA is a deterministic estimate: longest preparation time + estimated travel time (Haversine distance / 20 km/h) + five-minute handling allowance. When an address is absent, the six supported cities use approximate city-centre coordinates; other locations use an explicitly labeled fallback. These estimates are not road-routing guarantees.

## Evaluations

### Initial custom regression baseline (local, before the final sprint upgrade)

| Metric | Measured result |
|---|---:|
| Cases | 30 |
| Passed | 29 |
| Failed | 1 |
| Success rate | 96.67% |
| Detected guardrail violation rate | 0.00% |
| Mean agent tool calls | 1.4 |
| Mean latency | 19.96 s |
| Estimated cost | Not collected in this baseline |

The reported failure was case 28, the combined-restrictions scenario: the evaluator received neither a usable response nor an approval request after seven tool calls. The new agent node supplies a grounded fallback when Gemini produces empty text, and discovery now supports price/spice/ETA filters. The baseline is not a claim that the newer version has passed every scenario.

### Supplied-intent evaluation (actual assignment dataset)

Run at least 25 of the supplied intents end-to-end. Default execution declines approvals; the command below approves safe synthetic orders and can create simulated order rows:

```powershell
python evaluations/run_sample_intents.py --base-url https://twiggy-genie-tc9y.onrender.com --limit 30 --concurrency 2 --approve --input-usd-per-million 0.30 --output-usd-per-million 2.50
```

The prices are the model's listed standard paid-tier estimates for Gemini 3.5 Flash-Lite per million input/output tokens; actual billing or free-tier usage may differ. The runner captures token telemetry through LangGraph callbacks. Missing telemetry is reported as null rather than zero. If provider quota limits occur, use concurrency 1.

Results are written incrementally to `evaluations/results/sample_intents/summary.json`, `results.json` and `results.csv`. Review the detailed checks before publishing totals. The runner checks actual cart/order state and catalogue constraints; clarification/refusal checks include simple heuristics and require manual review. A detected violation rate is not proof that no safety failures are possible.

The supplied fifth intent has a ₹400 hard profile budget while requesting a result that needs the >₹2,000 confirmation threshold. The hard budget takes priority. Test a separate funded synthetic profile for the high-value flow and document the fixture conflict. Case 6's named restaurant also needs manual review against the seeded catalogue and a separate known-injection test.

<!-- EVAL_RESULTS_START -->
**Measured supplied-intent results**

| Metric | Result |
|---|---:|
| Supplied intents completed | 30 |
| Passed automated checks | 18 |
| Failed automated checks | 12 |
| Success rate | 60.00% |
| Detected constraint violation cases | 0 |
| Detected constraint violation rate | 0.00% |
| Execution errors | 3 |
| Average visible agent tool requests | 2.13 |
| Mean latency | 57.65 seconds |
| Total estimated cost | Unavailable (incomplete usage/pricing) |
| Cases with cost coverage | 24 |
| Cases requiring manual review | 13 |
<!-- EVAL_RESULTS_END -->

After the official run completes, execute `python evaluations/update_readme_eval.py` to insert the actual metrics above.

## Testing and deployment

```powershell
python -m unittest discover -s tests -p test_delivery_eta.py -v
python evaluations/verify_remote_mcp.py
python evaluations/run_evaluation.py
```

The delivery-unit tests cover actual address, city-centre fallback, multi-item prep time and fallback behavior. For deployment, generate the Linux-compatible dependencies from the working venv with `python prepare_deploy_requirements.py`. Use Python 3.12, a single Uvicorn worker, build command `pip install -r requirements.txt`, start command `uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT` and health path `/health`. Apply Alembic migrations and seed the cloud database before starting the service.

## Limitations

- Real food delivery, payments, group orders and actual routing are outside this prototype.
- The free hosting plan can cold-start and has limited CPU. In-memory Genie session state is lost on a service restart; persistent commerce records remain in PostgreSQL.
- The simulator is time-based, not a real courier GPS feed; the web history uses polling rather than pushed tracking events.
- Voice uses an audio-capable Gemini model (provider availability and quota apply) and browser permissions. Multilingual responses depend on the LLM; spoken output depends on installed voices.
- A public evaluation endpoint is required by the brief; production deployment would add quota controls, rate limiting, session persistence and further security/observability testing.

Built by Lohith Kumar B. R.
