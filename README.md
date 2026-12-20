# ToyLand

A responsive toy marketplace built with Django REST Framework, SQLite, React and Vite.

## Run locally

### Backend

```powershell
cd backend
python -m venv env
.\env\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate --run-syncdb
python manage.py seed_products --with-orders
python manage.py runserver 8000
```

Demo accounts: `Priya` and `Arjun`, both with password `secret123`. Priya is the seller account.

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

Vite runs at `http://localhost:3000`. Set `VITE_API_BASE_URL` in a local `.env` file if the API is elsewhere; see `.env.example`.

The seed command is repeatable. `--with-orders` adds six sample orders once. The catalog has 66 named products, including six members only Collector’s Edition toys and twelve recent additions. Product artwork is generated locally from each toy’s name and theme. Outdoor Play is intentionally empty for filter testing.

## Deploy separately

The frontend is a Vercel static site (`frontend/`); the Django API is configured as a free Render web service in `render.yaml`.

1. Import this GitHub repository into Vercel and set its **Root Directory** to `frontend`. Set the `VITE_API_BASE_URL` environment variable to the Render API URL (for example, `https://toyland-api-y1t4.onrender.com`), then deploy.
2. In Render, create a new Blueprint from this repository and apply `render.yaml`. The API uses SQLite on the free service, so database data is ephemeral and may be lost when the service restarts or redeploys.
3. If your Vercel production URL differs from `https://toy-land-ten.vercel.app`, update `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` on the Render API to that exact origin, then redeploy the API.
4. Create an initial seller/customer account or run `python manage.py seed_products` in the Render service shell to load demo products and demo accounts. The seed command resets the demo account passwords; do not use those accounts or passwords for real users.

For local development, the API uses SQLite. Production requires `DJANGO_SECRET_KEY`; set `DATABASE_URL` to use PostgreSQL for durable data. Do not commit `.env` files, secrets, or the local SQLite database.

## API notes

Requests are centralized in `frontend/src/api.js`. Login returns SimpleJWT access and refresh tokens and sets both as HttpOnly cookies. Cart rows have IDs distinct from product IDs. Checkout totals and order snapshots are calculated on the server.

## Scope

The core store, authentication, catalog, cart, checkout, orders, seller fulfillment/dashboard, wishlist, profile, addresses, notifications, reviews, CSV export and coupon validation endpoints are included. Card payment is simulated and never charges a card.
