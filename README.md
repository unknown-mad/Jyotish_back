# Jyotish API

FastAPI backend for Astro Jyotish app with PostgreSQL database.

## Setup

1. **Install dependencies**
   ```bash
   cd jyotish_api
   pip install -r requirements.txt
   ```

2. **Create PostgreSQL database**
   ```sql
   CREATE DATABASE jyotish_db;
   ```

3. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with your DATABASE_URL
   ```

4. **Run the server**
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

## API

- `GET /health` - Health check
- `POST /kundali/` - Generate Kundali (saves to DB)
- `GET /users/me` - Current user (placeholder)

### Vedika Integration

[Vedika Intelligence API](https://vedika.io) provides birth charts, AI astrology queries, and compatibility. Set `VEDIKA_API_KEY` in `.env` (get key at [vedika.io/dashboard](https://vedika.io/dashboard)).

- `POST /vedika/chart` - Birth chart (planets, houses, yogas, doshas)
- `POST /vedika/compatibility` - Ashtakoota matching
- `POST /vedika/astrology/query` - AI-powered astrology Q&A
- `GET /vedika/health` - Vedika API connectivity check

## Connect from React Native

Update `API_BASE_URL` in `jyotish/src/services/api.js` to your backend URL:
- Android emulator: `http://10.0.2.2:8000`
- iOS simulator: `http://localhost:8000`
- Physical device: `http://<your-machine-ip>:8000`
