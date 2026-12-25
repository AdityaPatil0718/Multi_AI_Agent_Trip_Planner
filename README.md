<div align="center">

# ✈️ TripMate AI 🌍

### One sentence in. A whole trip out.

**A multi-agent travel planner powered by LangGraph and Google Gemini**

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

You type where you want to go. Three agents gather flights, hotels and weather at the same time, then a fourth writes your plan:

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
    U(["🧑 <b>Traveller</b><br/>one sentence"])
    UI["💻 <b>Web UI</b><br/>HTML · CSS · JS"]
    API["⚡ <b>FastAPI</b><br/>POST /api/travel"]

    U --> UI
    UI -- "message + thread_id" --> API
    API -- "run_travel_agent()" --> GRAPH

    subgraph GRAPH["🧠 LangGraph pipeline · shared TravelState"]
        direction TB
        F["🛫 <b>Flight Agent</b><br/>✈️ AviationStack"]
        H["🏨 <b>Hotel Agent</b><br/>🔎 Tavily Search"]
        W["🌦️ <b>Weather Agent</b><br/>Gemini + OpenWeatherMap"]
        R["✨ <b>Final Agent</b><br/>💎 Google Gemini"]
        F -- "flight_results" --> R
        H -- "hotel_results" --> R
        W -- "weather_results" --> R
    end

    GRAPH -. "checkpoints by thread_id" .-> DB[("🐘 PostgreSQL")]
    R == "📄 Markdown travel plan" ==> OUT(["🎉 <b>Your trip</b><br/>view · copy · PDF"])

    classDef user fill:#FFC94A,stroke:#B7860B,color:#10233F,stroke-width:2px
    classDef app fill:#10233F,stroke:#5B8DEF,color:#FFFFFF,stroke-width:2px
    classDef agent fill:#1557D6,stroke:#9DBBFF,color:#FFFFFF,stroke-width:2px
    classDef db fill:#E3F4EA,stroke:#16A34A,color:#10233F,stroke-width:2px

    class U,OUT user
    class UI,API app
    class F,H,W,R agent
    class DB db
    style GRAPH fill:#E8F1F8,stroke:#1557D6,stroke-width:2px,stroke-dasharray:6 4,color:#10233F
```

| Agent | Mission | Powered by |
|---|---|---|
| 🛫 `flight_agent` | Looks up live flight status | AviationStack |
| 🏨 `hotel_agent` | Searches the web for hotels | Tavily API |
| 🌦️ `weather_agent` | Finds the destination, then fetches weather and forecast | Gemini + OpenWeatherMap |
| ✨ `final_agent` | Builds the itinerary and writes the final answer | Gemini |

The first three run in parallel, and `final_agent` waits for all of them. Each lookup has an 8-second limit. LangGraph saves one checkpoint per request to PostgreSQL by `thread_id`.

---

## 🔭 Watch the agents work

Every run can be traced in LangSmith, so you can see each agent and Gemini request.

The trace below is from before the optimisation, when the agents ran one after another.

![LangSmith trace of a TripMate run before optimisation](docs/langsmith-trace.png)

## **Response time fell from 34.68s to 8.74s, a 75% reduction (about 4× faster).**

![LangSmith trace of a TripMate run after optimisation](docs/optimized-langsmith-trace.png)


Measured in LangSmith on the same 5-day Japan trip request, one run each:

| Metric | Before | After | Reduction |
|---|---|---|---|
| Response time | 34.68s | 8.74s | **75%** |
| Tokens | 15.5K | 3.1K | 80% |
| Cost per request | $0.0129 | $0.0036 | 72% |
| LLM calls | 4 | 2 | 50% |

Timings vary by request and API speed. A later 5-day Dubai request took 12.02s.

### What changed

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
| Frontend | HTML, CSS, JavaScript, marked, html2pdf.js |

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
pip install fastapi uvicorn jinja2 pydantic python-dotenv certifi requests \
    langgraph langgraph-checkpoint-postgres langchain-core \
    langchain-google-genai langchain-mcp-adapters mcp \
    airportsdata pycountry "psycopg[binary]" tavily-python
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

`POST /api/travel`

```json
{
  "message": "Plan a 5 days Dubai trip from Dhaka",
  "thread_id": null
}
```

Response:

```json
{
  "success": true,
  "thread_id": "user_...",
  "answer": "Markdown travel plan",
  "flight_results": "...",
  "hotel_results": "...",
  "weather_results": "...",
  "itinerary": "...",
  "llm_calls": 2
}
```

An empty message returns `400`, and a failed run returns `500`, both with `success: false` and an `error` message.

`GET /health` returns the API status.

---

## 🎮 Try these

- 🗾 `Plan a complete 7 days Japan trip from India under 2 lakhs.`
- 🏙️ `Plan a 5 days Dubai trip from Delhi with flights, hotels and sightseeing.`
- 🏝️ `Plan a 7 days Thailand trip from India with budget hotels.`

---

## ⚠️ Turbulence ahead

- AviationStack provides live flight status, not ticket prices.
- The forecast covers only the next five intervals (about 15 hours), not your whole trip.
- Budgets are AI estimates. Verify prices, visas and timings before booking.
- This app plans trips. It does not book them.

---

## 🗺️ Next destinations

- [x] Run flight, hotel and weather agents in parallel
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