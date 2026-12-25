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

You type where you want to go. Four agents line up like an airport relay team and hand you back:

| | You get |
|---|---|
| 🧭 | Trip summary |
| 🛫 | Flight information |
| 🏨 | Hotel suggestions |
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
        F["🛫 <b>1 · Flight Agent</b><br/>✈️ AviationStack"]
        H["🏨 <b>2 · Hotel Agent</b><br/>🔎 Tavily Search"]
        I["🗓️ <b>3 · Itinerary Agent</b><br/>💎 Google Gemini"]
        R["✨ <b>4 · Final Agent</b><br/>💎 Google Gemini"]
        F -- "flight_results" --> H
        H -- "+ hotel_results" --> I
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
    class F,H,I,R agent
    class DB db
    style GRAPH fill:#E8F1F8,stroke:#1557D6,stroke-width:2px,stroke-dasharray:6 4,color:#10233F
```

| Agent | Mission | Powered by |
|---|---|---|
| 🛫 `flight_agent` | Fetches flight data for your request | AviationStack |
| 🏨 `hotel_agent` | Hunts the web for hotels | Tavily |
| 🗓️ `itinerary_agent` | Builds a practical, budget-aware plan | Gemini |
| ✨ `final_agent` | Polishes everything into the final answer | Gemini |

All four share one `TravelState`, and LangGraph saves checkpoints to PostgreSQL by `thread_id`.

---

## 🧰 Tech stack

| Layer | Tool |
|---|---|
| Orchestration | LangGraph |
| LLM | Google Gemini (`gemini-3.5-flash-lite`) |
| API | FastAPI |
| Memory | PostgreSQL via `PostgresSaver` |
| Flights | AviationStack |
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
pip install fastapi uvicorn python-dotenv certifi requests \
    langgraph langgraph-checkpoint-postgres langchain-core \
    langchain-google-genai tavily-python "psycopg[binary]"
```

### 4. Add your keys

Create a `.env` file in the project root:

```dotenv
DATABASE_URL=
GEMINI_API_KEY=
AVIATIONSTACK_API_KEY=
TAVILY_API_KEY=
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
| `DEFAULT_ORIGIN_IATA` | Your home airport code, for example `DAC` for Dhaka |
| `LANGSMITH_*` | Set tracing to `true` and add your key to watch the agents work |

> 🔐 Never commit `.env`. Add it to `.gitignore`.

### 5. Launch

```bash
uvicorn app:app --reload
```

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
  "answer": "Markdown travel plan"
}
```

---

## 🎮 Try these

- 🗾 `Plan a complete 7 days Japan trip from India under 2 lakhs.`
- 🏙️ `Plan a 5 days Dubai trip from Delhi with flights, hotels and sightseeing.`
- 🏝️ `Plan a 7 days Thailand trip from India with budget hotels.`

---

## ⚠️ Turbulence ahead

- The live flight API may not provide ticket prices.
- Budgets are AI estimates. Verify prices, visas and timings before booking.
- This app plans trips. It does not book them.

---

## 🗺️ Next destinations

- [ ] Run flight and hotel agents in parallel
- [ ] Use earlier messages in follow-up requests
- [ ] Stream agent progress to the UI
- [ ] Add weather and visa agents

---

## 📜 License

Released under the [MIT License](LICENSE).

---

<div align="center">

**If TripMate saved you 47 browser tabs, drop a ⭐**

*Bon voyage!* 🧳

</div>