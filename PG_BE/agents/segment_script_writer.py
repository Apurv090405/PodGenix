from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from prompts.segment_prompts import INTRO_SCRIPT_PROMPT, MAIN_SCRIPT_PROMPT, QA_SCRIPT_PROMPT, OUTRO_SCRIPT_PROMPT
from agents.word_count_calculator import WordCountCalculator
import json
import time
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage

# Define the state structure
class ScriptState(TypedDict):
    messages: Annotated[list[BaseMessage], "The messages in the conversation"]
    segment_type: str
    overview: str
    description: str
    word_count: int
    adjusted_word_count: int
    num_speakers: int
    context_instructions: str
    context_text: str

def clean_json_string(json_str: str) -> str:
    """Clean AI output to extract valid JSON"""
    start_idx = json_str.find('{')
    if start_idx == -1:
        raise ValueError("No JSON object found in response")
    
    brace_count = 0
    for i in range(start_idx, len(json_str)):
        if json_str[i] == '{':
            brace_count += 1
        elif json_str[i] == '}':
            brace_count -= 1
            if brace_count == 0:
                return json_str[start_idx:i+1]
    
    raise ValueError("Could not find complete JSON structure")

def generate_segment_script(segment: dict, num_speakers: int, segment_index: int, language: str = "en") -> dict:
    """
    Generate a podcast script for a single segment using a ReAct agent and type-specific prompt.
    Retries up to 2 times if word count is not met.
    """
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.7, api_key="AIzaSyB1xiMBbyXX-cwO9HDjOx6tVY-tpoFbRFI")
    
    segment_type = segment["type"]
    overview = segment["overview"]
    description = segment["description"]
    
    # Get word counts from segment data or use calculator as fallback
    if segment_type == "intro":
        target_words, ai_target_words = WordCountCalculator.calculate_intro_words()
        prompt_template = INTRO_SCRIPT_PROMPT
    elif segment_type == "main":
        # Use the word count from the segment data (dynamic)
        target_words = segment.get("word_count", 600)
        ai_target_words = int(target_words * (1 + WordCountCalculator.AI_BUFFER_PERCENTAGE / 100))
        prompt_template = MAIN_SCRIPT_PROMPT
    elif segment_type == "qa":
        target_words, ai_target_words = WordCountCalculator.calculate_qa_words()
        prompt_template = QA_SCRIPT_PROMPT
    elif segment_type == "outro":
        target_words, ai_target_words = WordCountCalculator.calculate_outro_words()
        prompt_template = OUTRO_SCRIPT_PROMPT
    else:
        raise ValueError(f"Unknown segment type: {segment_type}")
    
    prompt = prompt_template.format(
        overview=overview,
        description=description,
        word_count=target_words,
        adjusted_word_count=ai_target_words,
        num_speakers=num_speakers,
        language=language
    )
    
    checkpointer = MemorySaver()
    
    # Create agent using StateGraph
    def script_node(state: ScriptState) -> ScriptState:
        # Get the last message
        last_message = state["messages"][-1]
        
        # Create full prompt
        full_prompt = f"{prompt}\n\nUser request: {last_message.content}"
        
        # Get response from LLM
        response = llm.invoke(full_prompt)
        
        # Add AI response to messages
        state["messages"].append(AIMessage(content=response.content))
        return state
    
    # Create the graph
    workflow = StateGraph(ScriptState)
    workflow.add_node("script_writer", script_node)
    workflow.set_entry_point("script_writer")
    workflow.add_edge("script_writer", END)
    
    # Compile the graph
    agent = workflow.compile(checkpointer=checkpointer)
    
    # Create initial state
    initial_state = {
        "messages": [HumanMessage(content=f"Generate script for {segment_type} segment: {overview}")],
        "segment_type": segment_type,
        "overview": overview,
        "description": description,
        "word_count": target_words,
        "adjusted_word_count": ai_target_words,
        "num_speakers": num_speakers,
        "context_instructions": "",
        "context_text": ""
    }
    
    max_tries = 2
    for attempt in range(max_tries):
        # Add required configuration for LangGraph checkpointer
        config = {"configurable": {"thread_id": f"script_thread_{segment_index}_{attempt}"}}
        response = agent.invoke(initial_state, config)
        
        # Wait 10 seconds after API call to prevent rate limiting
        print(f"Waiting 10 seconds after {segment_type} script generation API call (attempt {attempt + 1})...")
        time.sleep(10)
        
        raw_content = response["messages"][-1].content
        
        try:
            cleaned_content = clean_json_string(raw_content)
            script_data = json.loads(cleaned_content)
            
            # Check if word count is met
            actual_word_count = script_data.get("word_count", 0)
            if actual_word_count >= target_words * 0.9:  # Allow 10% tolerance
                return script_data
            
            print(f"Attempt {attempt + 1}: Word count {actual_word_count} < target {target_words}")
            
        except (json.JSONDecodeError, ValueError) as e:
            print(f"Attempt {attempt + 1}: Failed to parse JSON: {e}")
            if attempt == max_tries - 1:
                raise ValueError(f"Failed to generate valid script after {max_tries} tries")
    
    # If we get here, return the last attempt with a warning
    return {
        "script": script_data.get("script", f"Failed to generate script for {segment_type} segment"),
        "word_count": script_data.get("word_count", 0),
        "warning": f"Word count target not met after {max_tries} tries. Closest: {actual_word_count}."
    }

def generate_segment_script_with_context(segment: dict, num_speakers: int, segment_index: int, 
                                       context_info: dict, speaker_profiles: list = None, language: str = "en") -> dict:
    """
    Generate a podcast script for a single segment with context from previous segments.
    """
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.7, api_key="AIzaSyB1xiMBbyXX-cwO9HDjOx6tVY-tpoFbRFI")
    
    segment_type = segment["type"]
    overview = segment["overview"]
    description = segment["description"]
    
    # Get word counts from segment data or use calculator as fallback
    if segment_type == "intro":
        target_words, ai_target_words = WordCountCalculator.calculate_intro_words()
        prompt_template = INTRO_SCRIPT_PROMPT
    elif segment_type == "main":
        # Use the word count from the segment data (dynamic)
        target_words = segment.get("word_count", 600)
        ai_target_words = int(target_words * (1 + WordCountCalculator.AI_BUFFER_PERCENTAGE / 100))
        prompt_template = MAIN_SCRIPT_PROMPT
    elif segment_type == "qa":
        target_words, ai_target_words = WordCountCalculator.calculate_qa_words()
        prompt_template = QA_SCRIPT_PROMPT
    elif segment_type == "outro":
        target_words, ai_target_words = WordCountCalculator.calculate_outro_words()
        prompt_template = OUTRO_SCRIPT_PROMPT
    else:
        raise ValueError(f"Unknown segment type: {segment_type}")
    
    # Add context information to the prompt
    context_instructions = context_info.get("context_instructions", "")
    previous_segments = context_info.get("previous_segments", [])
    key_points = context_info.get("key_points", [])
    references = context_info.get("references", [])
    
    # Add speaker information to context
    speaker_info = ""
    if speaker_profiles:
        speaker_info = "\nSPEAKER PROFILES:\n"
        for profile in speaker_profiles:
            speaker_info += f"- {profile['speaker_id']}: {profile['name']} ({profile['gender']}) - {profile['role']}\n"
            speaker_info += f"  Background: {profile['background']}\n"
            speaker_info += f"  Speaking Style: {profile['speaking_style']}\n"
        
        speaker_info += "\nIMPORTANT SPEAKER USAGE RULES:\n"
        speaker_info += "- ALWAYS use the exact speaker_id (Speaker1, Speaker2, etc.) in dialogue labels\n"
        speaker_info += "- Use the speaker's name and gender naturally in dialogue\n"
        speaker_info += "- Make dialogue consistent with each speaker's background and style\n"
        speaker_info += "- Reference speaker names and roles naturally in conversation\n"
    
    # Format context for the prompt
    context_text = ""
    if previous_segments:
        context_text += "PREVIOUS SEGMENTS CONTEXT:\n"
        for prev_seg in previous_segments:
            # Safely access fields with defaults
            seg_type = prev_seg.get('type', 'unknown')
            seg_overview = prev_seg.get('overview', 'No overview')
            seg_summary = prev_seg.get('summary', 'No summary available')
            
            context_text += f"- {seg_type.title()}: {seg_overview} - {seg_summary}\n"
        
        if key_points:
            context_text += f"\nKEY POINTS TO REFERENCE:\n"
            for point in key_points[:5]:  # Limit to 5 key points
                context_text += f"- {point}\n"
        
        if references:
            context_text += f"\nNATURAL REFERENCE PHRASES TO USE:\n"
            for ref in references[:3]:  # Limit to 3 references
                context_text += f"- {ref}\n"
    
    # Add speaker info to context text
    context_text += speaker_info
    
    prompt = prompt_template.format(
        overview=overview,
        description=description,
        word_count=target_words,
        adjusted_word_count=ai_target_words,
        num_speakers=num_speakers,
        language=language,
        context_instructions=context_instructions,
        context_text=context_text
    )
    
    checkpointer = MemorySaver()
    
    # Create agent using StateGraph
    def context_script_node(state: ScriptState) -> ScriptState:
        # Get the last message
        last_message = state["messages"][-1]
        
        # Create full prompt
        full_prompt = f"{prompt}\n\nUser request: {last_message.content}"
        
        # Get response from LLM
        response = llm.invoke(full_prompt)
        
        # Add AI response to messages
        state["messages"].append(AIMessage(content=response.content))
        return state
    
    # Create the graph
    workflow = StateGraph(ScriptState)
    workflow.add_node("context_script_writer", context_script_node)
    workflow.set_entry_point("context_script_writer")
    workflow.add_edge("context_script_writer", END)
    
    # Compile the graph
    agent = workflow.compile(checkpointer=checkpointer)
    
    # Create initial state
    initial_state = {
        "messages": [HumanMessage(content=f"Generate script for {segment_type} segment: {overview}")],
        "segment_type": segment_type,
        "overview": overview,
        "description": description,
        "word_count": target_words,
        "adjusted_word_count": ai_target_words,
        "num_speakers": num_speakers,
        "context_instructions": context_instructions,
        "context_text": context_text
    }
    
    max_tries = 2
    for attempt in range(max_tries):
        # Add required configuration for LangGraph checkpointer
        config = {"configurable": {"thread_id": f"context_script_thread_{segment_index}_{attempt}"}}
        response = agent.invoke(initial_state, config)
        
        # Wait 10 seconds after API call to prevent rate limiting
        print(f"Waiting 10 seconds after {segment_type} script generation API call (attempt {attempt + 1})...")
        time.sleep(10)
        
        raw_content = response["messages"][-1].content
        
        try:
            cleaned_content = clean_json_string(raw_content)
            script_data = json.loads(cleaned_content)
            
            # Check if word count is met
            actual_word_count = script_data.get("word_count", 0)
            if actual_word_count >= target_words * 0.9:  # Allow 10% tolerance
                return script_data
            
            print(f"Attempt {attempt + 1}: Word count {actual_word_count} < target {target_words}")
            
        except (json.JSONDecodeError, ValueError) as e:
            print(f"Attempt {attempt + 1}: Failed to parse JSON: {e}")
            if attempt == max_tries - 1:
                raise ValueError(f"Failed to generate valid script after {max_tries} tries")
    
    # If we get here, return the last attempt with a warning
    return {
        "script": script_data.get("script", f"Failed to generate script for {segment_type} segment"),
        "word_count": script_data.get("word_count", 0),
        "warning": f"Word count target not met after {max_tries} tries. Closest: {actual_word_count}."
    }

def generate_scripts_for_segments_with_context(segments: list, num_speakers: int, context_manager, speaker_profiles: list = None, language: str = "en") -> list:
    """
    Generate scripts for each segment sequentially with context awareness.
    """
    scripts = []
    
    for index, segment in enumerate(segments):
        print(f"Generating script for {segment['type']} segment {index + 1}/{len(segments)}...")
        print(f"Segment details: {segment.get('overview', 'No overview')} - {segment.get('description', 'No description')[:100]}...")
        
        # Ensure segment has all required fields
        required_fields = ['type', 'overview', 'description', 'word_count']
        for field in required_fields:
            if field not in segment:
                print(f"Warning: Missing required field '{field}' in segment {index + 1}")
                if field == 'type':
                    segment[field] = 'unknown'
                elif field == 'overview':
                    segment[field] = f'Segment {index + 1}'
                elif field == 'description':
                    segment[field] = 'No description available'
                elif field == 'word_count':
                    segment[field] = 600  # Default word count
        
        # Get context for this segment
        context_info = context_manager.get_context_for_segment(segment['type'], index)
        
        # Generate script with context and speaker profiles
        try:
            script_data = generate_segment_script_with_context(segment, num_speakers, index, context_info, speaker_profiles, language)
            scripts.append(script_data)
            print(f"✅ Successfully generated script for {segment['type']} segment {index + 1}")
            if script_data.get('script'):
                first_50_words = ' '.join(script_data['script'].split()[:50])
                print(f"Script preview: {first_50_words}...")
        except Exception as e:
            print(f"❌ Error generating script for {segment['type']} segment {index + 1}: {str(e)}")
            # Add fallback script data
            fallback_script = {
                "script": f"Speaker1: Welcome to our discussion about {segment.get('overview', 'this topic')}. {segment.get('description', 'Let us explore this together.')}",
                "word_count": 50,
                "warning": f"Fallback script due to error: {str(e)}"
            }
            scripts.append(fallback_script)
        
        # Add segment summary to context manager for next segments
        # Check if segment has analysis data, otherwise create basic summary
        if 'key_points' in segment and 'summary' in segment and segment['key_points'] and segment['summary']:
            context_manager.add_segment_summary(
                segment['type'],
                segment['overview'],
                segment['description'],
                segment['key_points'],
                segment['word_count']
            )
        else:
            # Create basic summary for segments without analysis
            basic_key_points = [
                f"Covered {segment['overview']}",
                f"Discussed {segment['description'][:50]}...",
                f"Segment type: {segment['type']}"
            ]
            basic_summary = f"{segment['type'].title()} segment about {segment['overview']}: {segment['description']}"
            
            context_manager.add_segment_summary(
                segment['type'],
                segment['overview'],
                segment['description'],
                basic_key_points,
                segment['word_count']
            )
    
    return scripts