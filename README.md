# Finn – AI expense manager

Track spending by typing it naturally ("swiggy 350", "uber 180 yesterday", "+stipend 30000"). Finn picks the category and date, shows how much you have left, and gives advice.

## Stack
- Backend: Python, FastAPI, SQLite
- AI: Anthropic Claude for personalised advice (optional; falls back to rule-based tips)
- Frontend: plain HTML, CSS and JavaScript served by the backend

## Project layout
```
app/            FastAPI backend (main, database, categorizer, insights, ai, config)
frontend/       index.html, style.css, app.js
tests/          pytest tests
.env.example    settings template
run.py          start the server
Dockerfile      container build
```

## Run locally
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
# edit .env and add ANTHROPIC_API_KEY (optional)
python run.py
```
Open http://127.0.0.1:8000

## Test
```bash
pytest
```

## Notes
- `.env` and the `finn.db` database are git-ignored. Never commit your API key.
- Single-user app with no login. Add authentication before putting it on the public internet.
- GitHub Pages cannot run the Python backend. Deploy to Render, Railway or any host that runs Docker.
