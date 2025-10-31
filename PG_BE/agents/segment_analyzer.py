from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
import json
import time
from typing import List, Dict, Any, TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage

# Define the state structure
class AnalysisState(TypedDict):
    messages: Annotated[list[BaseMessage], "The messages in the conversation"]
    segment_content: str
    segment_type: str
    overview: str
    description: str

class SegmentAnalyzer:
    """
    Analyzes podcast segments to extract key points and summaries for context maintenance.
    Uses minimal API calls by analyzing content efficiently.
    """
    
    def __init__(self, api_key: str):
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash", 
            temperature=0.3, 
            api_key=api_key
        )
        self.checkpointer = MemorySaver()
    
    def extract_key_points_and_summary(self, segment_content: str, segment_type: str, 
                                     overview: str, description: str) -> Dict[str, Any]:
        """
        Extract key points and summary from segment content with minimal API usage.
        """
        # Create a simple prompt for analysis
        analysis_prompt = f"""
        Analyze this {segment_type} segment content and extract:
        1. 3-5 key points (1 sentence each)
        2. A brief summary (2-3 sentences)
        
        Segment: {overview}
        Description: {description}
        Content: {segment_content[:500]}...  # First 500 chars for efficiency
        
        Return ONLY valid JSON:
        {{
            "key_points": ["point1", "point2", "point3"],
            "summary": "Brief summary of the segment content and main takeaways"
        }}
        """
        
        # Create agent for analysis using StateGraph
        def analysis_node(state: AnalysisState) -> AnalysisState:
            # Get the last message
            last_message = state["messages"][-1]
            
            # Create full prompt
            full_prompt = f"{analysis_prompt}\n\nUser request: {last_message.content}"
            
            # Get response from LLM
            response = self.llm.invoke(full_prompt)
            
            # Add AI response to messages
            state["messages"].append(AIMessage(content=response.content))
            return state
        
        # Create the graph
        workflow = StateGraph(AnalysisState)
        workflow.add_node("analyzer", analysis_node)
        workflow.set_entry_point("analyzer")
        workflow.add_edge("analyzer", END)
        
        # Compile the graph
        agent = workflow.compile(checkpointer=self.checkpointer)
        
        # Create initial state
        initial_state = {
            "messages": [HumanMessage(content=f"Analyze {segment_type} segment: {overview}")],
            "segment_content": segment_content,
            "segment_type": segment_type,
            "overview": overview,
            "description": description
        }
        
        try:
            response = agent.invoke(
                initial_state,
                config={"configurable": {"thread_id": f"analysis_thread_{segment_type}"}}
            )
            
            # Wait 10 seconds after API call to prevent rate limiting
            print(f"Waiting 10 seconds after {segment_type} analysis API call...")
            time.sleep(10)
            
            raw_content = response["messages"][-1].content
            # Extract JSON from response
            start_idx = raw_content.find('{')
            end_idx = raw_content.rfind('}') + 1
            if start_idx != -1 and end_idx != 0:
                json_content = raw_content[start_idx:end_idx]
                result = json.loads(json_content)
                return result
            else:
                # Fallback if JSON parsing fails
                return self._create_fallback_analysis(segment_type, overview, description)
                
        except Exception as e:
            print(f"Analysis failed for {segment_type} segment: {e}")
            return self._create_fallback_analysis(segment_type, overview, description)
    
    def _create_fallback_analysis(self, segment_type: str, overview: str, description: str) -> Dict[str, Any]:
        """
        Create fallback analysis when API call fails to minimize disruption.
        """
        if segment_type == "intro":
            key_points = [
                f"Introduced the topic: {overview}",
                f"Provided overview: {description}",
                "Set expectations for the podcast episode"
            ]
            summary = f"Introduction to {overview} with overview of what will be covered in the episode."
        elif segment_type == "main":
            key_points = [
                f"Explored main topic: {overview}",
                f"Discussed key aspects: {description}",
                "Provided detailed insights and analysis"
            ]
            summary = f"Main segment covering {overview} with detailed discussion and insights."
        elif segment_type == "qa":
            key_points = [
                f"Q&A session on: {overview}",
                "Addressed audience questions",
                "Provided additional clarifications"
            ]
            summary = f"Question and answer session addressing key points about {overview}."
        else:  # outro
            key_points = [
                f"Summarized key points about: {overview}",
                "Provided closing thoughts",
                "Set up for future episodes"
            ]
            summary = f"Conclusion summarizing the main points discussed about {overview}."
        
        return {
            "key_points": key_points,
            "summary": summary
        }
    
    def batch_analyze_segments(self, segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Analyze multiple segments in batch to minimize API calls.
        """
        analyzed_segments = []
        
        for i, segment in enumerate(segments):
            print(f"Analyzing {segment['type']} segment {i+1}/{len(segments)}...")
            
            # Extract key points and summary
            analysis = self.extract_key_points_and_summary(
                segment.get('script', ''),
                segment['type'],
                segment['overview'],
                segment['description']
            )
            
            # Add analysis to segment
            segment['key_points'] = analysis['key_points']
            segment['summary'] = analysis['summary']
            analyzed_segments.append(segment)
        
        return analyzed_segments 