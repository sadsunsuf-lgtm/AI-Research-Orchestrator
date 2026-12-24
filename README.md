# 🧬 AI Research Orchestrator

Enter a topic, and five agents research it one after the other. The result is a report with key insights, the source of
every insight, a quality check, charts and a list of sources, as PDF and Markdown.

It works as a web page (Streamlit), as an API (FastAPI) and in the terminal.

## The five agents

| Agent | What it does |
| --- | --- |
| 🔍 Research | Searches the web, and Wikipedia if the web search finds too little. No key is needed. Results that don't fit the topic are left out. |
| 📊 Analysis | Finds the key insights and notes which source each one comes from. With an AI key a language model writes them. Without one it picks the key sentences from the sources. |
| ✅ Validation | Checks every insight against its source: does the source exist, are the figures in it, does the wording fit? It flags what doesn't match and gives a score. |
| 📈 Visualization | Draws two charts: sources by website, and the words found in the most sources. |
| 📝 Writer | Writes the report and a short summary, with sources in APA, MLA, IEEE or Chicago style. The AI summary uses only insights that passed the check. |

If no sources are found, the app says so. It never fills a report with sample numbers.

## Start it on your computer

You need Python 3.9 or newer.

```bash
git clone https://github.com/sadsunsuf-lgtm/AI-Research-Orchestrator.git
cd AI-Research-Orchestrator
python -m venv venv
venv\Scripts\activate          # Windows. On Mac and Linux: source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Then open http://localhost:8501. This is enough: no key, database or Docker is needed.

### In the terminal

```bash
python main.py --topic "solar power in Pakistan"
python main.py --topic "solar power in Pakistan" --subtopics "cost, policy" --depth Deep --style MLA
python main.py --interactive
```

Each run is saved in its own folder under `outputs/`.

## Start it with Docker

This starts the web page, the API, PostgreSQL and Redis together.

```bash
docker compose up -d --build
```

- Web page: http://localhost:8501
- API: http://localhost:8000/docs

The database (port 5433) and Redis (port 6379) can only be reached from your own computer.

## Settings

All settings are optional. Copy `.env.example` to `.env` and fill in what you need. On Streamlit Cloud, put them in the
app's Secrets.

| Setting | What it is for |
| --- | --- |
| `GROQ_API_KEY` or `OPENAI_API_KEY` | AI insights and an AI summary. If both are set, Groq is used. |
| `SECRET_KEY` | Signs the API login tokens. Without it, everyone must log in again after a restart. |
| `DATABASE_URL` | A PostgreSQL address. Without it, a SQLite file is used. |
| `REDIS_URL` | A Redis address for the cache. Without it, the app uses its own memory. |
| `RESEARCH_DAILY_LIMIT` | Most research runs a day for the whole site. The default is 50, and 0 means no limit. |
| `ALLOWED_ORIGINS` | Websites that may call the API from a browser. |
| `POSTGRES_PASSWORD` | Only for Docker: the database password. Choose your own if others can use the computer. |

The number of sources, the number of insights and the AI models are in `config/config.yaml`.

## The web page

- **Research**: enter a topic, choose the depth and citation style, and download the report.
- **History**: your earlier reports. An account keeps them; without one they are gone when you close the page.
- **Analytics**: the numbers of your own research runs.
- **System**: which AI, database and cache are in use.
- **Help**: how to read a report.

## The API

Register, log in, and send the `access_token` as a Bearer token. Every user sees only their own research.

| Address | What it does |
| --- | --- |
| `POST /auth/register`, `POST /auth/login` | Create an account, get a token (valid for 24 hours) |
| `GET /auth/me` | The logged-in user |
| `POST /research/start` | Start a run: `{"topic": "solar power in Pakistan", "depth": "Quick"}` |
| `GET /research/{id}/status` | What the agents are doing now |
| `GET /research/{id}` | The finished run |
| `GET /research/{id}/report`, `/report.pdf` | The report as Markdown or PDF |
| `DELETE /research/{id}` | Delete a run from the history |
| `GET /research/history` | Your runs |
| `GET /agents`, `GET /health` | The agents, and whether everything works |

Passwords are stored as bcrypt hashes. After 5 wrong passwords a login is locked for 15 minutes.

## Project structure

```
app.py                  web page (Streamlit)
main.py                 terminal version
api/                    API (FastAPI), login and tokens
src/agents/             the five agents
src/orchestration/      runs the agents in order
src/utils/              language model, cache, text helpers
database/               users and research runs (SQLAlchemy)
config/config.yaml      depth, number of insights, AI models
tests/                  automatic tests
```

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The tests need no key and no internet.

## Good to know

- The agents read search result texts and the first part of Wikipedia articles, not whole web pages.
- The quality check compares the report with its sources. It can't know if a source itself is wrong, so open the source
  before you rely on an insight.
- The free web search is sometimes refused, mostly on cloud servers. Then only Wikipedia is used.
- The PDF can miss some letters of Urdu, Arabic and other scripts. The Markdown report always has the full text.
- There is no email check and no "forgot password".

Created by Sana Nasir
