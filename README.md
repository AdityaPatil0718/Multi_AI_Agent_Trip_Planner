<div align="center">

# ✈️ TripMate AI 🌍

### One sentence in. A whole trip out.

**A multi-agent travel planner with a supervisor, guardrails and human approval, powered by LangGraph and Google Gemini**

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-1C3C3C?style=for-the-badge)
![Gemini](https://img.shields.io/badge/Google-Gemini-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)](LICENSE)

*"Plan a 7 days Japan trip from India under 2 lakhs."*<br>
**Say less. The agents are boarding.** 🛫

</div>

---

## 🤯 What is this?

You type where you want to go. A supervisor checks the request and picks the agents it needs. You get a draft, then approve it or ask for changes:

| | You get |
|---|---|
| 🧭 | Trip summary |
| 🛫 | Flight information |
| 🏨 | Hotel suggestions |
| 🌦️ | Current weather, short forecast and weather-based advice |
| 🗓️ | Day-by-day itinerary |
| 💰 | Estimated budget |
| 💡 | Final recommendations |

Plus one-click **Copy** and **Download PDF**, because screenshots are so last season.

---

## 🧠 Meet the crew

```mermaid
flowchart TB
    U(["🧑 <b>Traveller</b>"]) --> S["🧭 <b>Supervisor + Guardrail</b><br/>💎 Gemini"]
    S -- "off-topic or unsafe" --> X(["⛔ <b>Blocked</b>"])
    S --> F["🛫 <b>Flight Agent</b><br/>AviationStack"]
    S --> H["🏨 <b>Hotel Agent</b><br/>Tavily"]
    S --> W["🌦️ <b>Weather Agent</b><br/>OpenWeatherMap"]
    F --> B["💰 <b>Budget Agent</b><br/>💎 Gemini"]
    H --> B
    W --> B
    B --> I["🗓️ <b>Itinerary Agent</b><br/>💎 Gemini"]
    I --> R{"👤 <b>Your review</b>"}
    R -- "revise (up to 3 times)" --> I
    R -- "approve" --> OUT(["🎉 <b>Your trip</b><br/>view · copy · PDF"])

    classDef user fill:#FFC94A,stroke:#B7860B,color:#10233F,stroke-width:2px
    classDef agent fill:#1557D6,stroke:#9DBBFF,color:#FFFFFF,stroke-width:2px
    classDef stop fill:#FDEAEA,stroke:#C9431F,color:#10233F,stroke-width:2px

    class U,R,OUT user
    class S,F,H,W,B,I agent
    class X stop
```

| Step | Mission | Powered by |
|---|---|---|
| 🧭 `supervisor` | Checks the request and chooses the agents | Gemini |
| 🛫 `flight_agent` | Looks up live flight status | AviationStack |
| 🏨 `hotel_agent` | Searches the web for hotels | Tavily API |
| 🌦️ `weather_agent` | Fetches current weather and a short forecast | OpenWeatherMap |
| 💰 `budget_agent` | Assesses whether the budget is realistic | Gemini |
| 🗓️ `itinerary_agent` | Writes the draft and revises it from your feedback | Gemini |
| 👤 `human_approval` | Pauses the graph until you respond | LangGraph `interrupt` |
| ✨ `final_agent` | Returns the approved draft, unchanged | No LLM call |

The selected flight, hotel and weather agents run in parallel, each with an 8-second limit. State is checkpointed in PostgreSQL by `thread_id`, so a paused draft can be resumed.

### 🛡️ Guardrails

- Unrelated, harmful or prompt-changing requests are blocked before any lookup runs
- Revision feedback is checked too
- If the check itself fails, nothing is processed and you are asked to retry
- Requests are limited to 2,000 characters and feedback to 1,000
- The plan's HTML is sanitised in the browser

---

## 🔭 Watch the agents work

Every run can be traced in LangSmith, so you can see each agent and Gemini request.

A blocked request stops at the supervisor. In one sample run it took **2.04s, 361 tokens and $0.0004**.

![LangSmith trace of a TripMate run before optimisation](docs/guardrills_trace.png)

### ⚡ Speed optimisation

These measurements were taken **before the supervisor, guardrails, budget agent and approval step were added**, so they do not describe the current workflow.

The trace below is from before the optimisation, when the agents ran one after another.

![LangSmith trace of a TripMate run before optimisation](docs/langsmith-trace.png)

### **Response time fell from 34.68s to 8.74s, a 75% reduction (about 4× faster).**

![LangSmith trace of a TripMate run after optimisation](docs/optimized-langsmith-trace.png)


Measured in LangSmith on the same 5-day Japan trip request, one run each:

| Metric | Before | After | Reduction |
|---|---|---|---|
| Response time | 34.68s | 8.74s | **75%** |
| Tokens | 15.5K | 3.1K | 80% |
| Cost per request | $0.0129 | $0.0036 | 72% |
| LLM calls | 4 | 2 | 50% |

Timings vary by request and API speed. A later 5-day Dubai request took 12.02s.

#### What changed in that optimisation

- Flight, hotel and weather lookups run in parallel instead of one after another
- The flight summary LLM call was removed
- The itinerary and final agents were merged, with shorter output
- Hotel and weather data are fetched directly instead of through MCP
- One checkpoint is saved per request instead of one after every step

---

## 🗂️ Project layout

```text
.
├── app.py                    # FastAPI app and routes
├── backend.py                # LangGraph agents and checkpointer
├── tools/
│   ├── flight_tool.py        # Route parsing and AviationStack requests
│   ├── mcp_client.py         # Destination extraction (MCP client)
│   ├── weather_mcp_server.py # Weather functions (also runs as an MCP server)
│   └── tavily_tool.py        # Hotel search via the Tavily API
├── requirements.txt
├── templates/
│   └── index.html
└── static/
    ├── style.css
    └── script.js
```

---

## 🧰 Tech stack

| Layer | Tool |
|---|---|
| Orchestration | LangGraph |
| LLM | Google Gemini (`gemini-3.5-flash-lite`) |
| API | FastAPI |
| Checkpoints | PostgreSQL via `AsyncPostgresSaver` |
| Flights | AviationStack REST API |
| Weather | OpenWeatherMap |
| Airport data | `airportsdata`, `pycountry` |
| Web search | Tavily |
| Tracing (optional) | LangSmith |
| Frontend | HTML, CSS, JavaScript, marked, html2pdf.js, DOMPurify |

---

## 🚀 Takeoff checklist

### 1. Clone

```bash
git clone https://github.com/<your-username>/Multi-AI-Agent_Trip_Planner.git
cd Multi-AI-Agent_Trip_Planner
```

### 2. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Add your keys

Create a `.env` file in the project root:

```dotenv
DATABASE_URL=
GEMINI_API_KEY=
AVIATIONSTACK_API_KEY=
TAVILY_API_KEY=
OPENWEATHER_API_KEY=
DEFAULT_ORIGIN_IATA=

# LangSmith (optional)
LANGSMITH_TRACING=
LANGSMITH_ENDPOINT=
LANGSMITH_API_KEY=
LANGSMITH_PROJECT=
```

| Variable | What goes here |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string (on Render, use the **External** Database URL) |
| `GEMINI_API_KEY` | Key from [Google AI Studio](https://aistudio.google.com/apikey) |
| `AVIATIONSTACK_API_KEY` | Key from [AviationStack](https://aviationstack.com/) |
| `TAVILY_API_KEY` | Key from [Tavily](https://tavily.com/) |
| `OPENWEATHER_API_KEY` | Key from [OpenWeatherMap](https://openweathermap.org/api) |
| `DEFAULT_ORIGIN_IATA` | Your home airport code. Defaults to `DEL` if the line is removed |
| `LANGSMITH_*` | Set tracing to `true` and add your key to watch the agents work |

> 🔐 Never commit `.env`. Add it to `.gitignore`.

### 5. Launch

```bash
uvicorn app:app --reload
# or: python app.py
```

> 🪟 On Windows, keep `--reload`. Without it, the async PostgreSQL driver may fail on the default event loop.

Open **http://127.0.0.1:8000** and pick a destination. 🎉

---

## 🔌 API

### Create a draft: `POST /api/travel`

```json
{
  "message": "Plan a 5 days Dubai trip from Dhaka"
}
```

Main response fields:

```json
{
  "success": true,
  "thread_id": "user_...",
  "answer": "Markdown draft",
  "requires_approval": true,
  "revisions_left": 3,
  "selected_agents": ["flight_agent", "hotel_agent", "itinerary_agent"],
  "guardrail_allowed": true,
  "llm_calls": 2
}
```

A blocked request returns `200` with `guardrail_allowed: false`, and the reason in `answer`.

### Review it: `POST /api/travel/approve`

```json
{
  "thread_id": "user_...",
  "approved": false,
  "feedback": "Reduce the hotel cost and add one free day"
}
```

`approved: false` returns a revised draft. `approved: true` returns the final plan.

### Errors

| Status | Meaning |
|---|---|
| `400` | Empty message, missing or blocked feedback, or revision limit reached |
| `409` | No draft is waiting for approval |
| `422` | Invalid request body, such as text over the length limit |
| `500` | The run failed |
| `503` | The guardrail check was unavailable |

`GET /health` returns the API status.

---

## 🎮 Try these

- 🗾 `Plan a complete 7 days Japan trip from India under 2 lakhs.`
- 🏙️ `Plan a 5 days Dubai trip from Delhi with flights, hotels and sightseeing.`
- 🏝️ `Plan a 7 days Thailand trip from India with budget hotels.`

## 🧪 Run the tests

```bash
pip install pytest httpx
python -m pytest -q
```

The tests use stand-ins for Gemini, the travel APIs and the database, so no real keys are needed.

---

## ⚠️ Turbulence ahead

- AviationStack provides live flight status, not ticket prices.
- The forecast covers only the next five intervals (about 15 hours), not your whole trip.
- Budgets are AI estimates. Verify prices, visas and timings before booking.
- This app plans trips. It does not book them.
- Refreshing the page removes the draft from the screen.

---

## 🗺️ Next destinations

- [x] Run flight, hotel and weather agents in parallel
- [x] Supervisor agent and input guardrails
- [x] Human-in-the-loop approval
- [ ] Use earlier messages in follow-up requests
- [ ] Stream agent progress to the UI
- [ ] Forecast for the actual travel dates
- [ ] Add a visa agent

---

## 📜 License

Released under the [MIT License](LICENSE).

---

<div align="center">

**If TripMate saved you 47 browser tabs, drop a ⭐**

*Bon voyage!* 🧳

</div>