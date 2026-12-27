# 20-minute Twiggy Genie walkthrough

Record your screen with microphone on. Keep the live Genie, Swagger, GitHub, Render dashboard, Neon dashboard, editor, terminal and MCP Inspector ready. Do not show .env, token values, database connection strings, provider keys or personal delivery coordinates. Sign up with a synthetic demo account. All orders are simulations.

## 0:00–1:15 — Introduction and problem

"Hi, I'm Lohith Kumar B. R. This is Twiggy Genie, a food-ordering assistant built with FastAPI, PostgreSQL, MCP and LangGraph. The goal is to let users order from any MCP-capable assistant or Twiggy's own chat without bypassing dietary constraints, allergens, budget or explicit human approval. I built all three required pieces and deployed the system so it can be used from a public URL."

Show live UI and repository. Mention dataset: 120 restaurants and 3,000 dishes across six cities.

## 1:15–3:00 — High-level architecture

Open ARCHITECTURE.md, diagram 1. Explain:
- React was not required; the frontend uses a responsive HTML/CSS/JS interface.
- FastAPI hosts REST, the MCP endpoint and the agent streaming API.
- MCP is the common tool boundary between external AI clients and the in-app agent.
- LangGraph manages the decision loop; Gemini interprets language. PostgreSQL persists the truth.

"The agent doesn't write directly to the database. It requests typed tools under the authenticated profile."

## 3:00–6:30 — Complete live ordering

Open /genie. Sign up/login with a fresh synthetic veg/peanut profile and ₹500 budget. Ask:
"Order something spicy under 300 rupees that arrives in 30 minutes, no peanuts, I'm vegetarian."
Show actual tool trace, filters, dish options, live cart and ETA. If no match, show safe alternative/clarification rather than fabricating a candidate. Demonstrate "make it two" only if the new total remains safe; otherwise show rejection. Ask to preview the order. First decline, verify no order. Preview again and approve. Show the actual tracking panel and simulated order stages. If time permits, demonstrate cancellation on an eligible order.

## 6:30–9:00 — Direct MCP client (important)

Open MCP Inspector using npx @modelcontextprotocol/inspector. Configure Streamable HTTP, remote /mcp. Create a new token through /api/eval/token; hide its value during recording. Connect and list the eight required tools. Show search_restaurants and get_menu schemas. Run a search with max_price, spice and ETA; verify returned veg/allergen-safe dishes. Show view_cart, and that invalid or missing confirmation cannot successfully place an order. Alternatively show the output of evaluations/verify_remote_mcp.py as a direct official-SDK smoke test. Only claim tests you actually ran.

## 9:00–11:30 — Database and backend

Show models, alembic migration history, seed script and Neon tables (don't show credentials). Explain stable dataset IDs, user/dish cart association, order/order_item and order_confirmation. Show guardrail_service.py and order_service.py. Demonstrate:
- vegetarian / Jain compatibility and allergen checks at backend
- hard budget logic
- rejection of closed restaurants
- ownership of cart and order
- code-controlled confirmation ID, five-minute expiry, used flag, snapshot comparison and transaction/row locks

"The confirmation is persisted server-side because an LLM can hallucinate or be tricked. Code verifies the ID, current cart, ownership, expiry and single use, even when a third-party MCP client calls the tools."

## 11:30–14:00 — Agent internals and decision routing

Open graph.py, nodes.py, guarded_tools.py and the confirmation/cancellation modules. Explain preference extraction, tool binding, route_after_tools, human interrupt, protected execution and final-response node. Show a fresh ambiguous message ("something nice"), one clarification, and a follow-up. Explain how narrower request restrictions combine with stored profile. Show the SSE service and visible trace.

"Ask when a required disambiguation is missing; act when the request is specific enough and a safe result can be verified. Ordering always needs a preview plus an explicit approval."

## 14:00–15:30 — ETA and status simulator

Show delivery_service.py and order_service.py. Explain Haversine + estimated travel at 20 km/h + prep + handling. A city centre is an approximation for profiles without coordinates, not a road ETA. Show max_eta_minutes filter at discovery. Explain PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED and cancellation eligibility. Show background loop in main.py.

## 15:30–17:15 — Bonus live features

Use microphone to speak a short order. Show transcript in composer, review it, click Send. Explain that backend Gemini audio transcription replaces unreliable browser recognition, and the transcript never auto-places an order. Enable spoken replies. Demonstrate Kannada or Hinglish:
"ನನಗೆ 300 ರೂಪಾಯಿಯ ಒಳಗೆ ಸಸ್ಯಾಹಾರಿ ಊಟ ಬೇಕು."
Show the meal-time suggestions. Mention that the same guardrails apply to every language.

## 17:15–18:45 — Evaluations and failure analysis (mandatory)

Open evaluations scripts and generated JSON/CSV summary. The initial baseline had 29/30 passes (96.67%), 0 detected violations, 1.4 visible tool calls, 19.96s mean latency. This was the old custom suite, not the final supplied-intent evaluation. Show actual final provided-dataset metrics after the run; don't invent them. Show cost telemetry and explain explicit paid-tier estimation vs real free/paid billing. If telemetry is incomplete, state that cost is unavailable.

Failure story: combined restrictions received no usable response/approval after seven tool calls. Added grounded fallback and tighter price/spice/ETA discovery. Show actual rerun outcome (not automatically "fixed"). Mention the conflicting ₹400 / high-value supplied intent. Describe checks, limitations and adversarial scenarios.

## 18:45–20:00 — Deployment and conclusion

Show Render live status, successful health, Neon data, GitHub README and architecture. Explain Python 3.12, cloud DB, one worker, environment-managed secrets and free-tier cold starts. State limitations (simulated delivery, in-memory session checkpoints, quota/cold starts, no real payments, history polling).

"Twiggy Genie is a complete MCP-enabled ordering prototype, with a shared backend, authenticated tools, conversational and voice UI, transactional confirmation, guardrails, structured evaluations and a live deployment. Thank you."

## Walkthrough readiness checklist

- [ ] Live deployment health and signup/login work
- [ ] Confirm exact remote /mcp URL with actual SDK/Inspector
- [ ] Successful direct MCP tool list and safe menu call
- [ ] Order preview and human decision demonstrated
- [ ] Allergen/diet/budget trap checked (including direct tools)
- [ ] Failed or invalid confirmation demonstrated without an order
- [ ] 25+ supplied intents run; actual summary in README
- [ ] Cost estimate or clear missing-telemetry explanation
- [ ] Kannada / Hinglish, mic and speech output demonstrated
- [ ] Documentation committed and public
- [ ] No secrets visible
