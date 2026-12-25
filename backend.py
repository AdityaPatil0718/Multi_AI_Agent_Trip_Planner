import os
import certifi
from dotenv import load_dotenv

load_dotenv()

os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

from typing import Any, TypedDict, Annotated
import operator
import uuid
import asyncio
import time
import psycopg
from psycopg.rows import dict_row

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langchain_core.messages import (
    AnyMessage,
    HumanMessage,
    AIMessage,
    SystemMessage,
)
from langchain_google_genai import ChatGoogleGenerativeAI

from tools.flight_tool import search_flights
from tools.tavily_tool import tavily_search
from tools.mcp_client import extract_destination
from tools.weather_mcp_server import get_current_weather, get_forecast

# Longest time any one lookup may hold up the response
LOOKUP_TIMEOUT_SECONDS = 8


def get_database_url():
    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise ValueError(
            "DATABASE_URL is missing. Please add your Render PostgreSQL External Database URL to .env"
        )

    return database_url


def normalize_content(content: Any) -> str:
    """Convert string or structured text content into a plain string."""
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        text_parts: list[str] = []

        for item in content:
            if isinstance(item, str):
                text_parts.append(item)
            elif isinstance(item, dict):
                text_value = item.get("text")
                if isinstance(text_value, str):
                    text_parts.append(text_value)

        return "\n".join(text_parts)

    return str(content)


async def run_lookup(name: str, func, *args):
    """Run a blocking lookup in a thread, with a time limit."""
    start = time.perf_counter()
    try:
        return await asyncio.wait_for(
            asyncio.to_thread(func, *args),
            timeout=LOOKUP_TIMEOUT_SECONDS,
        )
    except Exception as exc:
        # Keep details in the server log: request errors can contain API keys.
        print(f"{name} failed: {exc!r}")
        return f"{name} information unavailable."
    finally:
        print(f"{name}: {time.perf_counter() - start:.2f}s")


# =========================
# LLM
# =========================

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    api_key=os.getenv("GEMINI_API_KEY"),
)


# =========================
# State
# =========================

class TravelState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    user_query: str
    flight_results: str
    hotel_results: str
    itinerary: str
    llm_calls: int
    weather_results: str


# =========================
# Lookup Nodes (run in parallel)
# =========================

async def flight_agent(state: TravelState):
    # No LLM here: the final agent reads the API data directly.
    data = await run_lookup("Flight", search_flights, state["user_query"], 5)

    if data.startswith("Flight API request failed"):
        print(data)
        data = "Flight information unavailable."

    return {"flight_results": data}


async def hotel_agent(state: TravelState):
    # Direct Tavily call: top 5 results, snippets trimmed to 300 characters.
    data = await run_lookup(
        "Hotel", tavily_search, f"Best hotels for {state['user_query']}"
    )
    return {"hotel_results": data}


def fetch_weather(query: str):
    city = extract_destination(query)
    return (
        f"Current: {get_current_weather(city)}\n"
        f"Forecast: {get_forecast(city)}"
    )


async def weather_agent(state: TravelState):
    data = await run_lookup("Weather", fetch_weather, state["user_query"])
    # Only this parallel node writes llm_calls, so no reducer is needed.
    return {"weather_results": data, "llm_calls": 1}


# =========================
# Final Agent (itinerary + formatting in one LLM call)
# =========================

async def final_agent(state: TravelState):
    prompt = f"""
Create the travel plan for this request.

User Request:
{state['user_query']}

Flight Data:
{state['flight_results']}

Hotel Search Results:
{state['hotel_results']}

Weather Data:
{state['weather_results']}

Use these sections:
1. Trip Summary
2. Flight Information
3. Hotel Suggestions
4. Weather Information
5. Day-by-Day Itinerary
6. Estimated Budget
7. Final Recommendations

Rules:
- Be concise: short bullets, about 700 words. For trips over 7 days, group days.
- Never invent flight schedules, airline availability, ticket prices or durations.
- Say clearly when live flight data or prices are unavailable.
- Label budget figures as rough estimates.
- The forecast covers only the next few hours, not necessarily the travel dates.
"""

    start = time.perf_counter()
    response = await llm.ainvoke([
        SystemMessage(content="You are a professional travel planner."),
        HumanMessage(content=prompt),
    ])
    print(f"Final LLM: {time.perf_counter() - start:.2f}s")

    answer = normalize_content(response.content)

    return {
        "itinerary": answer,
        "messages": [AIMessage(content=answer)],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }


# =========================
# Build Graph
# =========================

graph = StateGraph(TravelState)

LOOKUPS = ["flight_agent", "hotel_agent", "weather_agent"]

graph.add_node("flight_agent", flight_agent)
graph.add_node("hotel_agent", hotel_agent)
graph.add_node("weather_agent", weather_agent)
graph.add_node("final_agent", final_agent)

for node in LOOKUPS:
    graph.add_edge(START, node)

graph.add_edge(LOOKUPS, "final_agent")  # waits for all three
graph.add_edge("final_agent", END)


# =========================
# PostgreSQL Checkpointer
# =========================

DATABASE_URL = get_database_url()

_conn = None
checkpointer = None
travel_graph = None


async def initialize_travel_graph():
    global _conn, checkpointer, travel_graph

    _conn = await psycopg.AsyncConnection.connect(
        DATABASE_URL,
        autocommit=True,
        row_factory=dict_row,
    )

    checkpointer = AsyncPostgresSaver(_conn)

    await checkpointer.setup()

    travel_graph = graph.compile(checkpointer=checkpointer)


async def close_travel_graph():
    global _conn, checkpointer, travel_graph

    if _conn is not None:
        await _conn.close()

    _conn = None
    checkpointer = None
    travel_graph = None


# =========================
# Function for FastAPI
# =========================

async def run_travel_agent(
    user_input: str,
    thread_id: str | None = None,
):
    if travel_graph is None:
        raise RuntimeError("Travel graph has not been initialized.")

    if not thread_id:
        thread_id = f"user_{uuid.uuid4().hex}"

    result = await travel_graph.ainvoke(
        {
            "messages": [HumanMessage(content=user_input)],
            "user_query": user_input,
            "flight_results": "",
            "hotel_results": "",
            "weather_results": "",
            "itinerary": "",
            "llm_calls": 0,
        },
        config={"configurable": {"thread_id": thread_id}},
        # Save one checkpoint at the end instead of after every step.
        durability="exit",
    )

    return {
        "thread_id": thread_id,
        "answer": result["messages"][-1].content,
        "flight_results": result.get("flight_results", ""),
        "hotel_results": result.get("hotel_results", ""),
        "weather_results": result.get("weather_results", ""),
        "itinerary": result.get("itinerary", ""),
        "llm_calls": result.get("llm_calls", 0),
    }