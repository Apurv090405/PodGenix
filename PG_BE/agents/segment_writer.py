from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from tools.news_fetcher import news_fetch
from tools.web_news_fetcher import web_news_fetch
from prompts.segment_prompts import SEGMENT_WRITER_PROMPT
from agents.word_count_calculator import WordCountCalculator
import time
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage

# Define the state structure
class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], "The messages in the conversation"]
    topic: str
    description: str
    location: str
    duration: int
    num_speakers: int

def get_segment_writer_agent(topic: str, description: str, location: str, duration: int, num_speakers: int, language: str = "en"):
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.7, api_key="AIzaSyB1xiMBbyXX-cwO9HDjOx6tVY-tpoFbRFI")
    
    # Use dynamic word count calculator based on duration
    word_counts = WordCountCalculator.get_dynamic_segment_word_counts(duration, num_speakers)
    total_words = word_counts["total_target"]
    num_main_segments = word_counts["num_main_segments"]
    
    prompt = SEGMENT_WRITER_PROMPT.format(
        topic=topic,
        description=description,
        location=location,
        language=language,
        duration=duration,
        num_speakers=num_speakers,
        total_words=total_words,
        num_main_segments=num_main_segments,
        intro_words=word_counts["intro"]["target"],
        outro_words=word_counts["outro"]["target"],
        qa_words=word_counts["qa"]["target"],
        main_segment_words=word_counts["main"]["target"]
    )
    
    tools = [news_fetch, web_news_fetch]
    checkpointer = MemorySaver()
    
    # Create a simple agent using StateGraph
    def agent_node(state: AgentState) -> AgentState:
        # Get the last message
        last_message = state["messages"][-1]
        
        # Check if we need to fetch news first
        if "news" not in state:
            news_results = []
            
            # Try API-based news fetch first
            try:
                print("🔍 Trying API-based news fetch...")
                news_results = news_fetch.invoke({"topic": state["topic"], "location": state["location"]})
                print(f"✅ API fetch: Found {len(news_results)} news articles")
            except Exception as e:
                print(f"⚠️  API news fetch failed: {e}")
            
            # If API failed or returned no results, try web scraping
            if not news_results:
                try:
                    print("🌐 Trying web scraping news fetch...")
                    news_results = web_news_fetch.invoke({"topic": state["topic"], "location": state["location"]})
                    print(f"✅ Web scraping: Found {len(news_results)} news articles")
                except Exception as e:
                    print(f"❌ Web scraping news fetch failed: {e}")
            
            state["news"] = news_results
        
        # Create a prompt with the tools available and news results
        tool_descriptions = "\n".join([f"- {tool.name}: {tool.description}" for tool in tools])
        news_info = f"\nNews articles found: {len(state.get('news', []))}"
        full_prompt = f"{prompt}\n\nAvailable tools:\n{tool_descriptions}{news_info}\n\nUser request: {last_message.content}"
        
        # Get response from LLM
        response = llm.invoke(full_prompt)
        
        # Add AI response to messages
        state["messages"].append(AIMessage(content=response.content))
        return state
    
    # Create the graph
    workflow = StateGraph(AgentState)
    workflow.add_node("agent", agent_node)
    workflow.set_entry_point("agent")
    workflow.add_edge("agent", END)
    
    # Compile the graph
    agent = workflow.compile(checkpointer=checkpointer)
    return agent

async def generate_segments_with_delay(topic: str, description: str, location: str, duration: int, num_speakers: int, language: str = "en"):
    """
    Generate segments with a 10-second delay after API call to prevent rate limiting.
    """
    print(f"🔍 Creating segment writer agent for topic: {topic}, language: {language}")
    segment_agent = get_segment_writer_agent(topic, description, location, duration, num_speakers, language)
    
    # Create initial state
    initial_state = {
        "messages": [HumanMessage(content=f"Generate segments for topic: {topic}")],
        "topic": topic,
        "description": description,
        "location": location,
        "duration": duration,
        "num_speakers": num_speakers
    }
    
    config = {"configurable": {"thread_id": "podcast_thread"}}
    print("🚀 Invoking segment agent...")
    response = segment_agent.invoke(initial_state, config)
    print(f"✅ Segment agent response received. Messages count: {len(response.get('messages', []))}")
    
    # Wait 10 seconds after API call to prevent rate limiting
    print("Waiting 10 seconds after segment generation API call...")
    time.sleep(10)
    
    return response