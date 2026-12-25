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

You type where you want to go. Five agents line up like an airport relay team and hand you back:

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
    API -- "run_travel_agent()" --> F

    subgraph GRAPH["🧠 LangGraph pipeline · shared TravelState"]
        direction TB
        F["🛫 <b>1 · Flight Agent</b><br/>✈️ AviationStack + Gemini"]
        H["🏨 <b>2 · Hotel Agent</b><br/>🔌 MCP · Tavily Search"]
        W["🌦️ <b>3 · Weather Agent</b><br/>🔌 MCP · OpenWeatherMap"]
        I["🗓️ <b>4 · Itinerary Agent</b><br/>💎 Google Gemini"]
        R["✨ <b>5 · Final Agent</b><br/>💎 Google Gemini"]
        F -- "flight_results" --> H
        H -- "+ hotel_results" --> W
        W -- "+ weather_results" --> I
        I -- "+ itinerary" --> R
    end

    GRAPH -. "checkpoints by thread_id" .-> DB[("🐘 PostgreSQL")]
    R == "📄 Markdown travel plan" ==> OUT(["🎉 <b>Your trip</b><br/>view · copy · PDF"])

    classDef user fill:#FFC94A,stroke:#B7860B,color:#10233F,stroke-width:2px
    classDef app fill:#10233F,stroke:#5B8DEF,color:#FFFFFF,stroke-width:2px
    classDef agent fill:#1557D6,stroke:#9DBBFF,color:#FFFFFF,stroke-width:2px
    classDef db fill:#E3F4EA,stroke:#16A34A,color:#10233F,stroke-width:2px

    class U,OUT user
    class UI,API app
    class F,H,W,I,R agent
    class DB db
    style GRAPH fill:#E8F1F8,stroke:#1557D6,stroke-width:2px,stroke-dasharray:6 4,color:#10233F
```

| Agent | Mission | Powered by |
|---|---|---|
| 🛫 `flight_agent` | Looks up live flight status and explains it | AviationStack + Gemini |
| 🏨 `hotel_agent` | Hunts the web for hotels | Tavily (remote MCP) |
| 🌦️ `weather_agent` | Finds the destination, then fetches weather and forecast | Gemini + local weather MCP server |
| 🗓️ `itinerary_agent` | Builds a practical, budget-aware plan | Gemini |
| ✨ `final_agent` | Polishes everything into the final answer | Gemini |

All five run in sequence, share one `TravelState`, and LangGraph saves checkpoints to PostgreSQL by `thread_id`.

### 🔌 MCP connections

| Server | Transport | Used for |
|---|---|---|
| Tavily | Streamable HTTP | Hotel search |
| Weather (`weather_mcp_server.py`) | stdio | `get_current_weather`, `get_forecast` |
| AviationStack (`aviationstack-mcp`) | stdio via `uvx` | Configured, but no agent calls it yet |

---

## 🔭 Watch the agents work

Every run can be traced in LangSmith, so you can see each agent, tool call and Gemini request.

![LangSmith trace of a TripMate run showing all five agents](docs/langsmith-trace.png)

One sample run for a 5-day Japan trip from India:

| Step | Time |
|---|---|
| 🛫 Flight agent | 4.91s |
| 🏨 Hotel agent | 6.71s |
| 🌦️ Weather agent | 9.39s |
| 🗓️ Itinerary agent | 5.27s |
| ✨ Final agent | 6.04s |
| **Whole run** | **34.68s · 15.5K tokens · $0.0129** |

---

## 🗂️ Project layout

```text
.
├── app.py                    # FastAPI app and routes
├── backend.py                # LangGraph agents and checkpointer
├── tools/
│   ├── flight_tool.py        # Route parsing and AviationStack requests
│   ├── mcp_client.py         # MCP connections and destination extraction
│   ├── weather_mcp_server.py # Local weather MCP server
│   └── tavily_tool.py        # Direct Tavily client (currently unused)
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
| Tool protocol | Model Context Protocol (MCP) |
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
    airportsdata pycountry "psycopg[binary]"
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
  "llm_calls": 4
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

- [ ] Run flight, hotel and weather agents in parallel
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