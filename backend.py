import os 
import certifi
from dotenv import load_dotenv

load_dotenv()

os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

from typing import TypedDict, Annotated
import operator
import uuid
import asyncio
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
# from tools.tavily_tool import tavily_search
from tools.flight_tool import search_flights
from tools.mcp_client import tavily_mcp_search, aviation_mcp_call, extract_destination, forecast_mcp_search, weather_mcp_search
from typing import Any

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


# =========================
# LLM
# =========================

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    api_key=os.getenv("GEMINI_API_KEY")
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
# Flight Agent
# =========================

# def flight_agent(state: TravelState):
#     query = state["user_query"]
#     flight_data = search_flights(query)

#     return {
#         "flight_results": flight_data,
#         "messages": [
#             AIMessage(content="Flight results fetched.")
#         ],
#         "llm_calls": state.get("llm_calls", 0) + 1
#     }




# Flight Tool Router Prompt
FLIGHT_AGENT_PROMPT = """
You are a travel flight expert.

User Query:
{query}

Airport Information:
{airport_data}

Airline Information:
{airline_data}

Generate:

1. Likely departure airport
2. Likely arrival airport
3. Airlines serving this route
4. Typical flight duration
5. Estimated airfare range
6. Peak season pricing warning
7. Booking advice

Return concise travel guidance.
"""




# Flight Agent

async def flight_agent(state: TravelState):
    print("\nINSIDE FLIGHT AGENT\n")

    query = state["user_query"]

    try:
        # Run synchronous HTTP requests outside the event loop.
        flight_data = await asyncio.to_thread(
            search_flights,
            query,
        )

        prompt = f"""
        You are an expert flight travel assistant.

        User Request:
        {query}

        Flight API Results:
        {flight_data}

        Instructions:
        1. Explain available flight information.
        2. Identify departure and arrival airports.
        3. Summarize airline and flight status when available.
        4. Never invent flight schedules or airline availability.
        5. Do not invent ticket prices or flight durations.
        6. Clearly mention when live flight data is unavailable.
        """

        response = await llm.ainvoke([
            SystemMessage(
                content="You are an expert flight travel planner."
            ),
            HumanMessage(content=prompt),
        ])

        flight_results = normalize_content(response.content)

    except Exception as exc:
        print(f"Flight agent error: {exc}")
        flight_results = (
            f"Flight information unavailable: {exc}"
        )

    return {
        "flight_results": flight_results,
        "messages": [
            AIMessage(content="Flight information processed.")
        ],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }





# =========================
# Hotel Agent
# =========================

async def hotel_agent(state: TravelState):
    print("\nINSIDE HOTEL AGENT\n")

    query = f"Best hotels for {state['user_query']}"

    try:
        tavily_response = await tavily_mcp_search(query)

        hotel_results = normalize_content(tavily_response)

    except Exception as exc:
        print(f"Hotel agent error: {exc}")
        hotel_results = f"Hotel information unavailable: {exc}"

    return {
        "hotel_results": hotel_results,
        "messages": [
            AIMessage(content="Hotel information fetched.")
        ],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }

# =========================
# Weather Agent
# =========================

async def weather_agent(state: TravelState):
    print("\nINSIDE WEATHER AGENT\n")

    try:
        city = extract_destination(state["user_query"])

        weather_data, forecast_data = await asyncio.gather(
            weather_mcp_search(city),
            forecast_mcp_search(city),
        )

        weather_data = normalize_content(weather_data)
        forecast_data = normalize_content(forecast_data)

        weather_results = f"""
        Current Weather:
        {weather_data}

        Forecast:
        {forecast_data}
        """

    except Exception as exc:
        print(f"Weather agent error: {exc}")
        weather_results = f"Weather information unavailable: {exc}"

    return {
        "weather_results": weather_results,
        "messages": [
            AIMessage(content="Weather information fetched")
        ],
    }



# =========================
# Itinerary Agent
# =========================
async def itinerary_agent(state: TravelState):
    prompt = f"""
Create a complete travel itinerary.

User Query:
{state['user_query']}

Flight Results:
{state['flight_results']}

Hotel Results:
{state['hotel_results']}

Weather Results:
{state['weather_results']}

Make the itinerary practical, budget-aware, and easy to follow.
"""

    response = await llm.ainvoke([
        SystemMessage(content="You are an expert travel planner."),
        HumanMessage(content=prompt),
    ])

    return {
        "itinerary": normalize_content(response.content),
        "messages": [response],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }



# =========================
# Final Response Agent
# =========================
async def final_agent(state: TravelState):
    final_prompt = f"""
Generate the final travel response for the user.

User Request:
{state['user_query']}

Flights:
{state['flight_results']}

Hotels:
{state['hotel_results']}

Weather:
{state['weather_results']}

Itinerary:
{state['itinerary']}

Format the final answer beautifully using these sections:

1. Trip Summary
2. Flight Information
3. Hotel Suggestions
4. Weather Information
5. Day-by-Day Itinerary
6. Estimated Budget
7. Final Recommendations

Important:
- Be clear and practical.
- Mention that live flight API may not provide ticket prices if pricing is unavailable.
- Include weather-based travel advice.
- Keep the response useful for real travel planning.
"""

    response = await llm.ainvoke([
        SystemMessage(
            content="You are a professional AI travel booking assistant."
        ),
        HumanMessage(content=final_prompt),
    ])

    return {
        "messages": [
            AIMessage(content=normalize_content(response.content))
        ],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }


# =========================
# Build Graph
# =========================

graph = StateGraph(TravelState)

graph.add_node("flight_agent", flight_agent)
graph.add_node("hotel_agent", hotel_agent)
graph.add_node("weather_agent", weather_agent)
graph.add_node("itinerary_agent", itinerary_agent)
graph.add_node("final_agent", final_agent)

graph.add_edge(START, "flight_agent")
graph.add_edge("flight_agent", "hotel_agent")
graph.add_edge("hotel_agent", "weather_agent")
graph.add_edge("weather_agent", "itinerary_agent")
graph.add_edge("itinerary_agent", "final_agent")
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

    travel_graph = graph.compile(
        checkpointer=checkpointer
    )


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

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    result = await travel_graph.ainvoke(
        {
            "messages": [
                HumanMessage(content=user_input)
            ],
            "user_query": user_input,
            "flight_results": "",
            "hotel_results": "",
            "weather_results": "",
            "itinerary": "",
            "llm_calls": 0,
        },
        config=config,
    )

    final_answer = result["messages"][-1].content

    return {
        "thread_id": thread_id,
        "answer": final_answer,
        "flight_results": result.get("flight_results", ""),
        "hotel_results": result.get("hotel_results", ""),
        "weather_results": result.get("weather_results", ""),
        "itinerary": result.get("itinerary", ""),
        "llm_calls": result.get("llm_calls", 0),
    }