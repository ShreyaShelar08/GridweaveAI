GRIDWEAVE - FRONTEND (React + Vite) CONNECTED TO THE FASTAPI BACKEND
====================================================================

FOLDER LAYOUT (put Srushti's backend folder next to "frontend"):
    GridWeave_Frontend_MVP/
        frontend/      <- this project
        backend/       <- Srushti's FastAPI project (copy it here, or keep it anywhere)

STEP 1 - START THE BACKEND (Terminal 1, inside the backend folder)
    venv\Scripts\activate
    uvicorn app.main:app --reload
  Check http://localhost:8000/health and http://localhost:8000/docs
  (Database: Neon connection string in backend\.env, see the backend README.)

STEP 2 - START THE FRONTEND (Terminal 2, inside the frontend folder)
    npm install
    npm run dev
  Open http://localhost:5173
  The top bar shows "API online" when the backend and database are reachable.

HOW THE CONNECTION WORKS
  The browser calls /api/...  ->  Vite forwards it to http://127.0.0.1:8000/... (the /api prefix is removed).
  Config: frontend/vite.config.js. If the backend runs on another port, change the target there.
  For a deployed backend, copy .env.example to .env and set VITE_API_URL=https://your-backend-url
  (and add your frontend URL to the backend's CORS list).

FIRST USE
  1. Open http://localhost:5173/register and create a seller and a buyer (use two browsers or log out between).
  2. The admin is created with:  python create_admin.py --email you@example.com --name "Your Name"  (in the backend folder).
  3. Password rules come from the backend (at least 8 characters).

TRY THE FULL WORKFLOW
  Seller : Register Plant -> (optional) Listings & Pricing -> Push Readings (simulated meter data)
  Buyer  : Marketplace -> Propose contract
  Seller : My Contracts -> Counter (or Accept)
  Buyer  : My Contracts -> Accept   (the party who did NOT make the last offer accepts)
  Seller : Earnings & Invoices -> Generate invoice (pick contract + dates that have readings)
  Buyer  : Payment -> Pay (test)    (invoice PDF and receipt PDF can be downloaded)
  Admin  : Users, Contracts, Billing & Reports (CSV/PDF), Audit Log & Health

FOLDER MAP (frontend/src)
  main.jsx, App.jsx          start-up and URL routing (/login, /register, /seller/..., /buyer/..., /admin/...)
  routes.jsx                 ONE list of pages per role (sidebar + URLs). Add a page = add one line
  services/api.js            HTTP client: Bearer token, automatic token refresh, readable errors, file downloads
  services/endpoints.js      one function per backend endpoint (matches http://localhost:8000/docs)
  context/AuthContext.jsx    login, register, logout, current user (role comes from the backend)
  context/ToastContext.jsx   the little confirmation/error messages
  hooks/useResource.js       load data from the API (loading / error / reload)
  pages/auth|seller|buyer|admin|shared/   one file per screen
  components/                layout, ui pieces, charts, modals
  utils/                     formatting, CSV export, recommendation fallback

WHAT THE BACKEND DOES DIFFERENTLY FROM THE FIRST DEMO UI
  - No separate "listing": a plant IS the listing (asking price + listed/unlisted status).
  - No plant approval step in the backend, so the admin page "Listed Plants" is read-only.
  - Contracts are negotiated (proposed -> negotiating -> active) with counter-offers.
  - Invoices are generated per contract and period from meter readings, not by one "run billing" button.
  - Payment is 2 steps (pay, then confirm in test mode).

KNOWN GAPS / NEXT STEPS
  - /ml/matches, /ml/forecast and /ml/price-recommendation have no documented response format yet.
    Recommendations use the ML result if it contains plant ids (and optional score), otherwise a local estimate.
    When Shreya's models return real data, send me an example response and the forecast chart can be added.
  - Real Razorpay Checkout is not wired (only the simulator mode PAYMENT_MODE=test).
  - Login tokens are kept in the browser's localStorage (fine for a prototype; use httpOnly cookies in production).
  - Maps: coordinates are typed or taken from "Use my current location".

COMMON PROBLEMS
  - "Cannot reach the server": backend not running, or wrong port in vite.config.js.
  - "Incorrect email or password": register first, or check the email spelling.
  - Blank page: read the terminal and browser console (F12); run npm install again in frontend.
  - Run npm commands in the frontend folder only.
