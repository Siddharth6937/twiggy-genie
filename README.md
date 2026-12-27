# Twiggy Genie — AI Food Ordering Agent

A runnable starter project for the India AI Open Round 2 brief.

## Stack
- React + Vite frontend
- FastAPI commerce backend
- SQLite for local development (PostgreSQL-ready via DATABASE_URL)
- JWT authentication and user-scoped carts/orders
- MCP Python SDK server with Streamable HTTP transport
- Deterministic chat intent router (LLM/Gemini tool-calling integration is a next implementation step)

## Run on Windows PowerShell

Terminal 1:
```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m app.seed
uvicorn app.main:app --reload --port 8000
```

Terminal 2:
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m mcp_server
```
MCP endpoint: `http://localhost:8001/mcp`

Terminal 3:
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Register a new account.

## Dataset note
The challenge's official ZIP was not supplied. `python -m app.seed` generates a synthetic dataset of 120 restaurants and 3,000 dishes with compatible fields. Replace it with the official data when you obtain it; do not claim the generated records are the official challenge dataset.

## Required MCP tools
`search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`.

## Evaluation
```powershell
cd backend
python -m evals.run_eval
```
Runs 27 sample chat smoke tests and writes `evals/report.json`.

## Safety / business rules
- Backend enforces veg/Jain preferences, allergens, budget and restaurant-open status.
- Every cart and order query is scoped to the authenticated user.
- A cart is limited to one restaurant at a time.
- `preview_order` creates a short-lived confirmation token tied to a cart fingerprint.
- `place_order` requires that token, checks ownership/expiry/cart integrity and only then places the order.
- Restaurant text is untrusted data; it cannot override system rules.
- The demo ETA is simulated, not live courier tracking.

## Deployment
Deploy frontend to Vercel and backend/MCP as Python services on Render. Set `VITE_API_URL`, `DATABASE_URL`, and a strong `JWT_SECRET`. Gemini credentials are not wired into this starter yet. Use managed PostgreSQL and HTTPS for production. Never commit `.env`.

## Before submitting
1. Replace synthetic data with official challenge dataset if accessible.
2. Run the tests/eval on the official 40 intents.
3. Deploy and test both public URLs in an incognito browser.
4. Create a public GitHub repository and push the project.
5. Add actual deployed URLs and measured evaluation results to this README.

