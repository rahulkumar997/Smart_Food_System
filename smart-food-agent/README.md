# Smart Food Agent

Budget-aware restaurant comparison project with a React/Vite frontend and
FastAPI backend. Food searches read restaurant and menu records from Supabase
PostgreSQL. Authentication endpoints are available; ordering and order tracking
are not implemented.

## Requirements

- Python 3.10 or later
- pip
- (For the planned frontend only) Node.js LTS and npm
- An authorized restaurant/menu data source for real restaurant results

## Start the backend demo (Windows PowerShell)

```powershell
cd .\backend
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

Using the virtual environment's Python explicitly avoids accidentally starting
FastAPI with a system Python that is missing project dependencies.

Open `http://127.0.0.1:8000/docs` for the interactive API docs. Check
`http://127.0.0.1:8000/health` for service status.

## Connect to Supabase PostgreSQL

1. In Supabase, open **Project Settings → Database** and copy a PostgreSQL
   connection string or the session pooler values. Use the database password,
   not the Supabase publishable or secret API key.
2. Copy `backend/.env.example` to `backend/.env` and set either `DATABASE_URL`
   or all of `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD`.
   Keep the `.env` file private; it is excluded by the root `.gitignore`.
3. Configure `JWT_SECRET_KEY` with a persistent random value in `backend/.env`
   to enable login tokens. Install backend requirements, initialize/update the
   application tables, and
   test the connection from PowerShell:

   ```powershell
   cd .\backend
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   python database.py --init-schema
   ```

The command creates `public.restaurants`, `public.menu_items`, and `public.users`
if missing, adds optional food-rating/review/image columns, makes delivery
charges nullable, then verifies the connection with `SELECT 1`. It does not add
sample records or create an initial user.
Populate these tables with real data before expecting search results. The
connection uses SSL and does not run when the module is imported. Do not paste
credentials into chat or commit `.env`.

### Food search and comparison endpoints

Each endpoint accepts JSON with `food_name`, `location`, optional `max_budget`,
`strict_total_budget` (defaults to true), optional comma-separated `preferences`
as an array, and `max_results` (1–5):

```json
{
  "food_name": "chicken biryani",
  "location": "Habra",
  "max_budget": 300,
  "strict_total_budget": true,
  "preferences": ["spicy", "Indian"],
  "max_results": 5
}
```

- `POST /search-food` searches available menu names/cuisines and restaurant
  locations.
- `POST /compare-food` returns up to five candidates with normalized scores,
  a best-value option, and an explanation.
- `POST /recommend-food` returns the best-value option and alternatives.

Strict total-budget searches exclude records if delivery/other charges are
missing or if their calculated total exceeds the budget. Turn off strict total
budget mode to filter by item price only; the response labels any total that
exceeds the budget or cannot be calculated. Ratings and review counts remain
null when there is no stored data.

### MCP restaurant tools

The MCP server reads the same PostgreSQL connection settings as the FastAPI
backend; it does not require `SUPABASE_URL` or `SUPABASE_KEY`. Install backend
requirements, configure `DATABASE_URL` or the `DB_*` values in `backend/.env`,
then run from the `backend` directory:

```powershell
.\.venv\Scripts\python.exe mcp_client.py
```

The MCP tools search restaurants by their stored `location`, search available
menu items, and retrieve a restaurant menu. The LangChain agent also requires
a Groq API key in `GROQ_API_KEY` in `backend/.env`. Keep this key private.

The `/recommend-food` endpoint ranks options with a deterministic weighted
score; it does not call an LLM. It combines rating quality (shrunk toward a
3.5/5 scoring prior with 20 pseudo-reviews), review confidence, item price,
total cost, delivery fee, delivery time, and preference matches. Missing
signals are omitted and weights renormalized. The prior only adjusts ranking;
it is never shown as an actual restaurant or food rating. The optional MCP
LangChain agent described above uses Groq for natural-language tool
orchestration.

### Customer support chatbot

The React app includes a support chat that calls `POST /api/support/chat`.
LangChain's `ChatGroq` handles general questions about using SmartBite. Set
your Groq API key as `GROQ_API_KEY` in the private `backend/.env` file; never
put it in frontend environment variables or commit it. The chat sends its
conversation to Groq for processing, so users are warned not to submit
passwords, payment information, one-time codes, or private account details.
The chatbot cannot access accounts or place, cancel, or track orders.

Start the backend from `backend` using the project environment:

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

The chat request is limited to ten messages with a maximum of 2,000 characters
per message. Missing Groq configuration returns a clear service-unavailable
response; provider errors return a retryable assistant-unavailable response.

### Supabase food tables

`public.restaurants`: `id`, `name`, `location`, nullable `rating` and
`review_count`, nullable `delivery_fee` and `other_charges`, `charges_verified`,
nullable `delivery_minutes`, and `is_available`.

`public.menu_items`: `id`, `restaurant_id`, `name`, nullable `cuisine`,
`price`, nullable `rating`, `review_count`, nullable `image_url`,
`price_verified`, and `is_available`.

Enter only actual restaurant/menu information in Supabase Table Editor or load
it from a licensed provider. Empty tables correctly return an empty result.

## Frontend status

The React/Vite frontend is now implemented as a demo interface. Start it from
a second PowerShell window:

```powershell
cd .\frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The comparison interface calls
`http://127.0.0.1:8000/compare-food` by default. Set `VITE_API_URL` in the
frontend environment if the backend runs at a different address.

## Where to get project resources

Use authorized, documented sources; do not scrape private food-delivery
endpoints or use customer/order data without permission.

- Python installation: <https://www.python.org/downloads/>
- FastAPI framework: <https://fastapi.tiangolo.com/>
- Uvicorn server: <https://www.uvicorn.org/>
- React documentation: <https://react.dev/learn>
- Vite guide (for setting up the currently missing frontend tooling):
  <https://vite.dev/guide/>
- Google Places API can provide place/location information, not authoritative
  live menu prices or delivery charges:
  <https://developers.google.com/maps/documentation/places/web-service>
- OpenStreetMap data/services have usage and attribution policies; they do not
  provide restaurant menus or delivery prices:
  <https://www.openstreetmap.org/copyright>

For live Swiggy/Zomato menus, prices, offers, and orders, request official
partner/developer access from the relevant provider and follow its contract,
authentication, rate-limit, and data-retention requirements. No provider API
or credentials are configured in this repository. Do not put API keys in
source code; load them from local environment variables (for example a
git-ignored `.env` file) once a provider has been selected.

## Project requirements described in `content.txt`

The intended product covers food/cuisine and location search, budget limits,
restaurant/menu results, rating and charge comparisons, coupon discovery,
recommendations, cart review, and optionally preferences and order tracking.
Food search and restaurant comparison use rows stored in the Supabase tables.
Add only real, authorized restaurant/menu data. Login, ordering, order
tracking, saved preferences, and external AI model integration are not
implemented.