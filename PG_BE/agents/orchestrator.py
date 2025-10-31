from agents.segment_writer import get_segment_writer_agent, generate_segments_with_delay
from agents.segment_script_writer import generate_scripts_for_segments_with_context
from agents.context_manager import PodcastContextManager
from agents.segment_analyzer import SegmentAnalyzer
from agents.speaker_partitioner import SpeakerPartitioner
from agents.piper_tts_service import PiperTTSService
from agents.speaker_analyzer import SpeakerAnalyzer
from langchain_google_genai import ChatGoogleGenerativeAI
import json
import time

def generate_speaker_profiles(topic: str, description: str, location: str, num_speakers: int, tone: str, language: str = "en") -> list:
    """
    Generate speaker profiles with names and genders for consistent script generation.
    
    Args:
        topic: Podcast topic
        description: Podcast description
        location: Podcast location
        num_speakers: Number of speakers
        tone: Podcast tone
        
    Returns:
        List of speaker profiles with name, gender, and characteristics
    """
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.7, api_key="AIzaSyB1xiMBbyXX-cwO9HDjOx6tVY-tpoFbRFI")
    
    prompt = f"""
    Generate speaker profiles for a podcast with the following details:
    
    Topic: {topic}
    Description: {description}
    Location: {location}
    Language: {language}
    Number of speakers: {num_speakers}
    Tone: {tone}
    
    Create realistic speaker profiles that would be appropriate for this podcast topic and tone.
    Each speaker should have:
    - A realistic name that fits the topic, location, and language
    - A clear gender (male/female)
    - Professional background relevant to the topic
    - Speaking characteristics that match the tone
    
    Guidelines:
    - Speaker1 should be the host/main presenter
    - Speaker2+ should be guests/experts relevant to the topic
    - Names should be culturally appropriate for the location and language
    - Gender distribution should be balanced when possible
    - Professional backgrounds should be diverse and relevant
    - Speaking characteristics should match the tone (professional, casual, etc.)
    - Consider the cultural context of the language and location
    
    Return ONLY a valid JSON array in this exact format:
    [
        {{
            "speaker_id": "Speaker1",
            "name": "Realistic Name",
            "gender": "male|female",
            "role": "Host/Expert/Professional",
            "background": "Brief professional background",
            "speaking_style": "Brief description of speaking style"
        }},
        {{
            "speaker_id": "Speaker2",
            "name": "Realistic Name",
            "gender": "male|female", 
            "role": "Expert/Professional",
            "background": "Brief professional background",
            "speaking_style": "Brief description of speaking style"
        }}
    ]
    
    Generate exactly {num_speakers} speakers.
    """
    
    try:
        response = llm.invoke(prompt)
        raw_content = response.content
        
        # Clean and parse JSON
        start_idx = raw_content.find('[')
        if start_idx == -1:
            raise ValueError("No JSON array found in response")
        
        bracket_count = 0
        for i in range(start_idx, len(raw_content)):
            if raw_content[i] == '[':
                bracket_count += 1
            elif raw_content[i] == ']':
                bracket_count -= 1
                if bracket_count == 0:
                    json_content = raw_content[start_idx:i+1]
                    break
        else:
            raise ValueError("Could not find complete JSON structure")
        
        speaker_profiles = json.loads(json_content)
        
        # Validate the profiles
        if len(speaker_profiles) != num_speakers:
            raise ValueError(f"Expected {num_speakers} speakers, got {len(speaker_profiles)}")
        
        for i, profile in enumerate(speaker_profiles):
            required_fields = ['speaker_id', 'name', 'gender', 'role', 'background', 'speaking_style']
            for field in required_fields:
                if field not in profile:
                    raise ValueError(f"Missing required field '{field}' in speaker profile {i+1}")
            
            if profile['gender'] not in ['male', 'female']:
                raise ValueError(f"Invalid gender '{profile['gender']}' in speaker profile {i+1}")
        
        print(f"Generated {len(speaker_profiles)} speaker profiles:")
        for profile in speaker_profiles:
            print(f"  {profile['speaker_id']}: {profile['name']} ({profile['gender']}) - {profile['role']}")
        
        return speaker_profiles
        
    except Exception as e:
        print(f"Failed to generate speaker profiles: {e}")
        # Fallback to default profiles
        fallback_profiles = []
        for i in range(num_speakers):
            gender = "male" if i % 2 == 0 else "female"
            name = f"Alex {i+1}" if gender == "male" else f"Sarah {i+1}"
            role = "Host" if i == 0 else f"Expert {i}"
            
            fallback_profiles.append({
                "speaker_id": f"Speaker{i+1}",
                "name": name,
                "gender": gender,
                "role": role,
                "background": f"Professional in {topic.lower()}",
                "speaking_style": f"{tone} and engaging"
            })
        
        print(f"Using fallback speaker profiles:")
        for profile in fallback_profiles:
            print(f"  {profile['speaker_id']}: {profile['name']} ({profile['gender']}) - {profile['role']}")
        
        return fallback_profiles

def clean_json_string(json_str: str) -> str:
    """Clean AI output to extract valid JSON"""
    start_idx = json_str.find('[')
    if start_idx == -1:
        raise ValueError("No JSON array found in response")
    
    bracket_count = 0
    for i in range(start_idx, len(json_str)):
        if json_str[i] == '[':
            bracket_count += 1
        elif json_str[i] == ']':
            bracket_count -= 1
            if bracket_count == 0:
                return json_str[start_idx:i+1]
    
    raise ValueError("Could not find complete JSON structure")

async def orchestrate_podcast_generation(topic: str, description: str, location: str, duration: int, num_speakers: int, generate_audio: bool = False, speaker_voices: list = None, tone: str = "neutral", language: str = "en") -> dict:
    # Initialize context manager for maintaining segment continuity
    context_manager = PodcastContextManager()
    
    # Step 0: Generate speaker profiles with names and genders
    print("Generating speaker profiles...")
    speaker_profiles = generate_speaker_profiles(topic, description, location, num_speakers, tone, language)
    
    # Step 1: Generate segments using segment writer agent with delay
    print("Starting segment generation...")
    response = await generate_segments_with_delay(topic, description, location, duration, num_speakers, language)
    
    try:
        raw_content = response["messages"][-1].content
        cleaned_content = clean_json_string(raw_content)
        segments = json.loads(cleaned_content)
    except (json.JSONDecodeError, ValueError) as e:
        raise ValueError(f"Failed to parse segments from AI response: {e}")
    
    # Step 2: Generate scripts for each segment sequentially with context awareness
    print("Starting script generation for segments with context...")
    scripts = generate_scripts_for_segments_with_context(segments, num_speakers, context_manager, speaker_profiles, language)
    
    # Debug: Print segment information
    print("\n=== SEGMENT DEBUG INFO ===")
    for i, segment in enumerate(segments):
        print(f"Segment {i+1}: {segment.get('type', 'unknown')} - {segment.get('overview', 'No overview')}")
        if 'script' in segment:
            script_text = segment['script']
            first_100_words = ' '.join(script_text.split()[:100])
            print(f"First 100 words: {first_100_words}...")
        print("-" * 50)
    print("=== END SEGMENT DEBUG ===\n")
    
    # Step 3: Add basic context data without API calls to avoid quota issues
    print("Adding basic context data...")
    # Ensure all segments have basic summary data
    for segment in segments:
        if 'key_points' not in segment:
            segment['key_points'] = [
                f"Covered {segment['overview']}",
                f"Discussed {segment['description'][:50]}...",
                f"Segment type: {segment['type']}"
            ]
        if 'summary' not in segment:
            segment['summary'] = f"{segment['type'].title()} segment about {segment['overview']}: {segment['description']}"
    
    # Combine segments with their scripts
    result = []
    for segment, script_data in zip(segments, scripts):
        result.append({
            "type": segment["type"],
            "overview": segment["overview"],
            "description": segment["description"],
            "word_count": segment["word_count"],
            "script": script_data["script"],
            "script_word_count": script_data["word_count"],
            "warning": script_data["warning"],
            "key_points": segment.get("key_points", []),
            "summary": segment.get("summary", ""),
            "context_flow": context_manager.get_full_context_summary()
        })
    
    # Step 4: Partition scripts by speakers (for both single and multi-speaker)
    print("Partitioning scripts by speakers...")
    partitioner = SpeakerPartitioner()
    partitioned_segments = partitioner.partition_podcast_segments(result, num_speakers)
    
    # Add speaker statistics
    speaker_stats = partitioner.get_speaker_statistics(partitioned_segments)
    
    # Generate audio if requested
    if generate_audio:
        print("Generating audio files...")
        try:
            # Step 4.1: Assign voices using user-provided selection or simple alternating method
            print("Assigning voices...")
            speaker_analyzer = SpeakerAnalyzer("dummy_key")  # Won't be used for API calls
            
            # Use provided speaker voices if available, otherwise use language-specific voices
            if speaker_voices and len(speaker_voices) >= num_speakers:
                voice_mapping = {}
                for i in range(num_speakers):
                    speaker_name = f"Speaker{i+1}"
                    voice_mapping[speaker_name] = speaker_voices[i]
                print(f"✅ Using user-provided voices: {voice_mapping}")
            else:
                # Use language-specific voices from VoiceManager
                from agents.voice_manager import VoiceManager
                voice_manager = VoiceManager()
                language_voices = voice_manager.get_voices_for_language(language, num_speakers)
                
                voice_mapping = {}
                for i in range(num_speakers):
                    speaker_name = f"Speaker{i+1}"
                    voice_mapping[speaker_name] = language_voices[i] if i < len(language_voices) else language_voices[0]
                
                print(f"✅ Using language-specific voices for '{language}' with {num_speakers} speakers:")
                for speaker, voice in voice_mapping.items():
                    voice_info = voice_manager.get_voice_info(voice)
                    gender = voice_info.get('gender', 'unknown') if voice_info else 'unknown'
                    print(f"   {speaker} -> {voice} ({gender})")
            
            # Create minimal analysis for compatibility
            speaker_analysis = {
                'voice_mapping': voice_mapping,
                'speaker_profiles': {},
                'total_speakers': len(voice_mapping),
                'gender_distribution': {'male': 0, 'female': 0}
            }
            
            tts_service = PiperTTSService(voice_mapping=voice_mapping, tone=tone)
            
            # Step 4.2: Generate audio with appropriate voices
            audio_segments = tts_service.generate_audio_for_podcast(partitioned_segments)
            
            # Combine all audio into single file
            combined_audio_path = tts_service.combine_audio_segments(audio_segments, f"podcast_{topic.replace(' ', '_')}.wav")
            
            # Add audio information to result
            for i, segment in enumerate(audio_segments):
                if i < len(result):
                    result[i].update({
                        "speaker_segments": segment.get("speaker_segments", []),
                        "speakers_in_segment": segment.get("speakers_in_segment", []),
                        "total_speaker_segments": segment.get("total_speaker_segments", 0),
                        "audio_segments": segment.get("audio_segments", []),
                        "total_audio_duration": segment.get("total_audio_duration", 0)
                    })
            
            # Add global audio information
            audio_stats = tts_service.get_audio_statistics(audio_segments)
            result.append({
                "type": "audio_info",
                "combined_audio_file": combined_audio_path,
                "audio_statistics": audio_stats,
                "speaker_statistics": speaker_stats,
                "speaker_analysis": speaker_analysis
            })
            
        except Exception as e:
            print(f"Audio generation failed: {e}")
            # Still return partitioned segments without audio
            for i, segment in enumerate(partitioned_segments):
                if i < len(result):
                    result[i].update({
                        "speaker_segments": segment.get("speaker_segments", []),
                        "speakers_in_segment": segment.get("speakers_in_segment", []),
                        "total_speaker_segments": segment.get("total_speaker_segments", 0),
                        "audio_error": str(e)
                    })
    else:
        # Just add speaker partitioning without audio
        for i, segment in enumerate(partitioned_segments):
            if i < len(result):
                result[i].update({
                    "speaker_segments": segment.get("speaker_segments", []),
                    "speakers_in_segment": segment.get("speakers_in_segment", []),
                    "total_speaker_segments": segment.get("total_speaker_segments", 0)
                })
        
        # Add speaker statistics
        result.append({
            "type": "speaker_info",
            "speaker_statistics": speaker_stats
        })
    
    return result