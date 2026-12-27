# Twiggy Genie — Architecture

## 1. Scope and design decisions

Twiggy Genie consists of a commerce backend, an authenticated remote MCP server, and a first-party web agent. External assistants and Genie use the same commerce tool surface. FastAPI runs the REST API, MCP Streamable HTTP application, Genie SSE routes and the static web interface in one service. Neon PostgreSQL persists commerce records; Render hosts the application.

The system is an ordering simulation, not a payment processor or delivery integration. The LLM interprets human intent, but database-backed services enforce state transitions and authorization.

## 2. Component diagram

```mermaid
flowchart LR
  USER[Customer] --> WEB[Responsive Genie UI]
  WEB -->|Bearer JWT + SSE| ORCH[Genie service]
  ORCH --> GRAPH[LangGraph]
  GRAPH --> MODEL[Gemini]
  GRAPH --> MT[MCP client]
  EXTERNAL[Claude / Cursor / Inspector] -->|Bearer token| MCP[Streamable HTTP /mcp]
  MT --> MCP
  WEB -->|Authenticated REST| API[FastAPI REST routers]
  WEB -->|WAV upload| STT[Gemini transcription endpoint]
  MCP --> AUTH[Authentication and user context]
  API --> AUTH
  AUTH --> SVC[Commerce / guardrail services]
  SVC --> DB[(PostgreSQL)]
  BG[10-second order simulator] --> DB
```

### Why this separation?

- Commerce services stay independent of the LLM and expose deterministic business rules.
- MCP is an interoperable tool boundary; a third-party assistant does not need to implement food catalogue or database logic.
- LangGraph gives us explicit state, routing, tool execution and a resumable human approval interrupt.
- The web UI visualizes tool calls and cart changes, rather than trusting natural-language claims about a purchase.
- PostgreSQL provides durable state, foreign keys, checks and transactional row locks.

## 3. Data model

```mermaid
erDiagram
    RESTAURANT ||--o{ DISH : serves
    USER ||--o{ CART_ITEM : owns
    DISH ||--o{ CART_ITEM : selected
    USER ||--o{ ORDER_CONFIRMATION : requests
    USER ||--o{ ORDER : owns
    ORDER ||--o{ ORDER_ITEM : contains
    DISH ||--o{ ORDER_ITEM : references
```

| Entity | Purpose |
|---|---|
| restaurants | City, cuisine, coordinates, rating, description, open status and hours |
| dishes | Restaurant ID, food type, Jain compatibility, allergens, spice, price, preparation time |
| users | Account/profile, diet, allergens, city, budget and delivery coordinates |
| cart_items | User–dish association and quantity |
| order_confirmations | User ID, validated cart snapshot, total, expiry and used flag |
| orders | User ID, total, lifecycle status, creation time, ETA and distance |
| order_items | Immutable ordered dish name, quantity, price and subtotal |

The supplied seed data uses stable restaurant and dish identifiers. Alembic manages database evolution. Spice level accepts 0–5 because 430 supplied dishes are non-spicy. Price and quantity validation and user-scoped queries preserve commerce consistency.

## 4. Authentication and isolation

A new user account is created on signup; credentials are checked at login. The authenticated bearer token determines the user context of every protected commerce route and MCP tool. The model does not choose which user owns a cart or order. The mandated evaluator route creates a new synthetic profile and returns a usable token:

`POST /api/eval/token`

Profile options include veg, Jain, eggetarian and nonveg, city, allergens and budget. Authentication is checked independently of LLM decisions.

## 5. Agent control flow

```mermaid
flowchart TD
  START([User message]) --> PREF[Extract intent / effective preferences]
  PREF --> AGENT[Gemini agent]
  AGENT --> ASK[Clarification or grounded response]
  AGENT -->|Tool requests| GUARD[Guarded tool execution]
  GUARD -->|Search / cart / tracking| MCP[MCP tool]
  MCP --> AGENT
  GUARD -->|Tool limit or completion| FINAL[Final response / grounded fallback]
  GUARD -->|Validated order preview| HITL{Pause for approval}
  HITL -->|Decline| END([End this action])
  HITL -->|Approve normal order| EXEC[Protected execution node]
  HITL -->|Approve high-value order| SECOND{Additional approval}
  SECOND -->|Yes| EXEC
  SECOND -->|No| END
  EXEC -->|MCP place_order| DB[(Order transaction)]
  DB --> RESPONSE[Verified result + live cart]
  ASK --> END
  FINAL --> END
  RESPONSE --> END
```

The preference extractor captures narrower restrictions; it cannot grant itself authority to weaken persistent restrictions. The agent uses history for multi-turn edits. When the request lacks the information needed for an action, it asks a focused clarifying question, e.g. cuisine preference or which item to change. When candidates are clear and safe, it acts using MCP tools.

The graph exposes catalog/cart/history/preview tools during reasoning, not raw order placement and cancellation. A dedicated cancellation request/approval branch protects cancellation; a dedicated order execution node performs checkout after approval. The final-response node handles exhausted tool iterations and empty LLM responses using available verified tool data. The fallback is helpful rather than claiming an unverified purchase.

The service streams preference, tool_call, tool_result, message, confirmation_required, cart, usage and done events. Some stages emit updates rather than token-by-token deltas. The UI separates messages, tool traces and cart. Graph checkpoints are in memory for the current prototype; per-session locks serialize requests.

## 6. Why the confirmation ID lives in code

```mermaid
sequenceDiagram
    participant U as Customer
    participant G as Genie / external client
    participant M as MCP server
    participant D as PostgreSQL
    U->>G: Request checkout
    G->>M: preview_order
    M->>D: Lock user, validate cart, create snapshot
    D-->>M: Confirmation record + expiry
    M-->>G: Preview + confirmation ID
    G-->>U: Show verified total and ask approval
    U->>G: Explicitly approve
    Note over G,M: >₹2,000 requires additional approval
    G->>M: place_order(confirmation_id, confirmed, additional_confirmation)
    M->>D: Lock confirmation and user; validate expiry, ownership, unused, cart snapshot
    D-->>M: Commit order/items, mark used, clear cart
    M-->>G: Verified order result
    G-->>U: Order confirmation and tracking
```

The server—not the LLM—creates and persists the confirmation ID. It is bound to the authenticated user and validated cart, expires after approximately five minutes, and cannot be reused. A change to the cart or estimate invalidates the preview. Transactional row locks and the used flag protect against duplicate checkout. The hard budget and restaurant/diet/allergen checks are repeated at checkout.

An external MCP caller still needs to obtain consent before sending confirmation flags; the MCP server can verify the capability and explicit fields, not independently observe the human's intent inside another assistant. Genie enforces its own approval screen and interrupt.

## 7. Guardrails and threat model

| Threat | Defense |
|---|---|
| Allergic user requests forbidden item | Persistent allergen checks; additional chat allergies narrow discovery; rejected unsafe mutation |
| Vegetarian / Jain / egg restriction bypass | Diet filtering and server-side dish validation |
| Prompt injection in restaurant descriptions | Descriptions excluded from discovery responses; remaining data untrusted |
| Budget manipulation | Hard profile budget and cart total validation; narrower chat request enforced via effective preferences and filters |
| High-value order | Additional approval above ₹2,000 |
| Expired or stolen confirmation | Ownership, expiry and used checks |
| Cart changed between preview and checkout | Revalidate and compare stored snapshot |
| Closed restaurant | Availability checks and rejection at checkout |
| Cross-user order manipulation | Authenticated user scope |
| Repeated confirmation clicks | Per-session lock and database locks/single-use confirmation |
| Voice mistaken transcription | Transcript inserted into composer, user edits/sends; no auto-order or auto-confirm |

These are layers of defense, not a guarantee of universal safety. In particular, hidden tests should exercise the direct MCP interface, not only prompt-level behavior. The account hard budget and allergy/diet constraints take precedence over convenience. A brief-specific public token endpoint and LLM access require production rate limiting and abuse monitoring.

## 8. Delivery and simulator

Haversine calculates straight-line distance from saved delivery coordinates. If there are no coordinates, city-centre estimates are used for known dataset cities. Unknown-city fallback is explicitly labeled. For a dish or order:

`estimated ETA = max(preparation minutes) + ceil(distance / 20 km/h × 60) + 5 minutes`

Discovery and checkout use the same calculation. Multi-restaurant orders use the maximum distance/longest prep as a simple estimate, not optimal routing. A restaurant cannot take orders when its seeded availability flag is false.

```mermaid
stateDiagram-v2
    [*] --> PLACED
    PLACED --> ACCEPTED
    ACCEPTED --> PREPARING
    PREPARING --> OUT_FOR_DELIVERY
    OUT_FOR_DELIVERY --> DELIVERED
    PLACED --> CANCELLED
    ACCEPTED --> CANCELLED
    PREPARING --> CANCELLED
    DELIVERED --> [*]
    CANCELLED --> [*]
```

The simulator advances active orders based on elapsed time, both periodically and on tracking reads. The background loop runs every ten seconds while the service is active and uses row locks to avoid conflicting updates. Cancellation is limited to eligible stages. Tracking returns remaining minutes and delivery distance; the UI periodically refreshes order history.

## 9. Voice and multilingual UX

The browser records a short microphone clip, converts it to 16 kHz mono PCM WAV, and uploads it to an authenticated transcription endpoint. Gemini transcribes the words; the browser inserts editable text into the chat input. Audio is not intentionally stored by the app. Provider handling is subject to provider terms. Browser text-to-speech can read approved assistant replies. English, Hinglish and Kannada natural-language input use the same tool and approval paths. Time-of-day suggestions use IST and do not alter safety constraints.

## 10. Observability and evaluation

The custom local regression baseline was 29/30 with 0 detected violations, 1.4 visible tool requests per case and 19.96 seconds mean latency. Cost was not collected for that run. Case 28 failed because no usable response/approval arrived after seven tool calls. A grounded response fallback and tighter discovery filters were added afterward. Rerun the failing scenario; do not report it fixed without a passing retest.

The supplied dataset runner provisions a new user per case, streams the real agent, inspects cart/orders and verifies returned catalogue information. It writes structured JSON/CSV, calculates success/violation counts/tool requests/latency and estimates cost from captured token usage plus explicit pricing. Some semantic checks are heuristic and should be manually reviewed. Missing usage metadata is unknown, not free. An inconsistent high-value intent with a ₹400 hard budget is documented rather than weakened. Use the remote SDK smoke test and MCP Inspector to verify the direct protocol independently.

## 11. Deployment and operational tradeoffs

Render runs a single Python 3.12 Uvicorn service with an exposed HTTPS URL and /health. Neon hosts the database; Alembic and the seed script initialize it. Secrets are passed via environment settings, not source control. The service's in-memory graph/session store and free hosting intentionally keep infrastructure simple for the submission. A production evolution would add durable checkpointing, rate limits for public test users, connection/pool tuning, more comprehensive isolation and concurrency tests, metrics/tracing, real routing, payment integration and pushed order updates.
