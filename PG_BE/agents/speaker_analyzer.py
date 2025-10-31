from langchain_google_genai import ChatGoogleGenerativeAI
import json
import re
from typing import Dict, List, Optional
from dataclasses import dataclass

@dataclass
class SpeakerProfile:
    """Represents a speaker profile with gender and characteristics"""
    speaker_name: str
    gender: str  # "male", "female", or "neutral"
    confidence: float
    characteristics: List[str]
    suggested_voice: str

class SpeakerAnalyzer:
    """
    Analyzes speaker characteristics and determines gender for voice assignment.
    Uses LLM to analyze speaker dialogue patterns and characteristics.
    """
    
    def __init__(self, api_key: str):
        """
        Initialize the speaker analyzer.
        
        Args:
            api_key: Google API key for Gemini
        """
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash", 
            temperature=0.3, 
            api_key=api_key
        )
    
    def analyze_speaker_gender(self, speaker_segments: List[Dict]) -> Dict[str, SpeakerProfile]:
        """
        Analyze speaker characteristics and determine gender for voice assignment.
        
        Args:
            speaker_segments: List of speaker segments with text
            
        Returns:
            Dictionary mapping speaker names to SpeakerProfile objects
        """
        # Group segments by speaker
        speaker_texts = {}
        for segment in speaker_segments:
            speaker = segment['speaker']
            text = segment['text']
            
            if speaker not in speaker_texts:
                speaker_texts[speaker] = []
            speaker_texts[speaker].append(text)
        
        # Analyze each speaker
        speaker_profiles = {}
        
        for speaker, texts in speaker_texts.items():
            # Combine all text from this speaker
            combined_text = " ".join(texts)
            
            # Analyze the speaker
            profile = self._analyze_single_speaker(speaker, combined_text)
            speaker_profiles[speaker] = profile
        
        return speaker_profiles
    
    def get_simple_voice_assignment(self, speaker_segments: List[Dict]) -> Dict[str, str]:
        """
        Get simple voice assignment without API calls to avoid quota issues.
        Alternates between male and female voices.
        
        Args:
            speaker_segments: List of speaker segments with text
            
        Returns:
            Dictionary mapping speaker names to voice names
        """
        # Get unique speakers
        speakers = list(set(segment['speaker'] for segment in speaker_segments))
        speakers.sort()  # Consistent ordering
        
        # Available voices from the provided list
        female_voices = [
            "af_heart", "af_alloy", "af_aoede", "af_bella", "af_jessica", 
            "af_kore", "af_nicole", "af_nova", "af_river", "af_sarah", "af_sky"
        ]
        
        male_voices = [
            "am_adam", "am_echo", "am_eric", "am_fenrir", "am_liam", 
            "am_michael", "am_onyx", "am_puck", "am_santa"
        ]
        
        voice_mapping = {}
        
        # Alternate between male and female voices
        for i, speaker in enumerate(speakers):
            if i % 2 == 0:
                # Even index: use female voice
                voice_mapping[speaker] = female_voices[i % len(female_voices)]
            else:
                # Odd index: use male voice
                voice_mapping[speaker] = male_voices[i % len(male_voices)]
        
        print(f"✅ Simple voice assignment (no API calls): {voice_mapping}")
        return voice_mapping
    
    def _analyze_single_speaker(self, speaker_name: str, text: str) -> SpeakerProfile:
        """
        Analyze a single speaker's characteristics and determine gender.
        
        Args:
            speaker_name: Name of the speaker (e.g., "Speaker1")
            text: Combined text from this speaker
            
        Returns:
            SpeakerProfile object
        """
        # Create analysis prompt
        prompt = f"""
        Analyze the following speaker's dialogue and determine their gender and characteristics for voice assignment.

        Speaker: {speaker_name}
        Dialogue: "{text}"

        Please analyze:
        1. Gender indicators (pronouns, name references, speaking patterns)
        2. Speaking style and characteristics
        3. Confidence level in gender determination
        4. Suggested voice type

        Consider:
        - Direct gender indicators (I'm a man/woman, he/she pronouns)
        - Name references that might indicate gender (Sarah, Dr. Johnson, Raj, etc.)
        - Speaking patterns and style
        - Professional context clues
        - If unclear, make a reasonable assumption based on context

        IMPORTANT: 
        - Do NOT use "neutral" gender. Choose either "male" or "female" based on the best available evidence.
        - If speaker mentions their name (e.g., "I'm Raj"), use that name to determine gender
        - Ensure gender consistency with any mentioned names

        Return ONLY a valid JSON object in this exact format:
        {{
            "gender": "male|female",
            "confidence": 0.0-1.0,
            "characteristics": ["characteristic1", "characteristic2"],
            "reasoning": "Brief explanation of gender determination",
            "suggested_voice": "male_voice|female_voice"
        }}
        """
        
        try:
            response = self.llm.invoke(prompt)
            content = response.content.strip()
            
            # Clean and parse JSON
            json_start = content.find('{')
            json_end = content.rfind('}') + 1
            
            if json_start != -1 and json_end > json_start:
                json_str = content[json_start:json_end]
                data = json.loads(json_str)
                
                # Ensure gender is not neutral
                gender = data.get('gender', 'female')
                if gender == 'neutral':
                    gender = 'female'  # Default to female for neutral
                
                # Create speaker profile
                profile = SpeakerProfile(
                    speaker_name=speaker_name,
                    gender=gender,
                    confidence=float(data.get('confidence', 0.5)),
                    characteristics=data.get('characteristics', []),
                    suggested_voice=data.get('suggested_voice', 'female_voice')
                )
                
                return profile
            else:
                # Fallback if JSON parsing fails
                return self._create_fallback_profile(speaker_name)
                
        except Exception as e:
            print(f"Error analyzing speaker {speaker_name}: {e}")
            # Check if it's a quota error
            if "quota" in str(e).lower() or "429" in str(e):
                print("⚠️  API quota exceeded, using fallback assignment")
            return self._create_fallback_profile(speaker_name)
    
    def _create_fallback_profile(self, speaker_name: str) -> SpeakerProfile:
        """Create a fallback profile when analysis fails"""
        # Default to female for fallback (more common in podcast hosting)
        return SpeakerProfile(
            speaker_name=speaker_name,
            gender="female",
            confidence=0.3,
            characteristics=["fallback_assignment"],
            suggested_voice="female_voice"
        )
    
    def get_voice_mapping(self, speaker_profiles: Dict[str, SpeakerProfile]) -> Dict[str, str]:
        """
        Generate voice mapping based on speaker profiles.
        Ensures each speaker gets a unique voice from the provided voice list.
        
        Args:
            speaker_profiles: Dictionary of speaker profiles
            
        Returns:
            Dictionary mapping speaker names to voice names
        """
        voice_mapping = {}
        
        # Available voices from the provided list
        # Female voices (🚺)
        female_voices = [
            "af_heart", "af_alloy", "af_aoede", "af_bella", "af_jessica", 
            "af_kore", "af_nicole", "af_nova", "af_river", "af_sarah", "af_sky"
        ]
        
        # Male voices (🚹)  
        male_voices = [
            "am_adam", "am_echo", "am_eric", "am_fenrir", "am_liam", 
            "am_michael", "am_onyx", "am_puck", "am_santa"
        ]
        
        # Track used voices to ensure uniqueness
        used_voices = set()
        
        # Sort speakers by name for consistent assignment
        sorted_speakers = sorted(speaker_profiles.items())
        
        # Assign voices based on gender, ensuring uniqueness
        for speaker, profile in sorted_speakers:
            if profile.gender == "male":
                # Find first available male voice
                for voice in male_voices:
                    if voice not in used_voices:
                        voice_mapping[speaker] = voice
                        used_voices.add(voice)
                        break
                else:
                    # If all male voices used, use first available female voice
                    for voice in female_voices:
                        if voice not in used_voices:
                            voice_mapping[speaker] = voice
                            used_voices.add(voice)
                            break
                            
            elif profile.gender == "female":
                # Find first available female voice
                for voice in female_voices:
                    if voice not in used_voices:
                        voice_mapping[speaker] = voice
                        used_voices.add(voice)
                        break
                else:
                    # If all female voices used, use first available male voice
                    for voice in male_voices:
                        if voice not in used_voices:
                            voice_mapping[speaker] = voice
                            used_voices.add(voice)
                            break
            else:
                # For any other case, prefer female voices first, then male
                for voice in female_voices + male_voices:
                    if voice not in used_voices:
                        voice_mapping[speaker] = voice
                        used_voices.add(voice)
                        break
        
        # Verify all speakers have unique voices
        assigned_voices = list(voice_mapping.values())
        if len(assigned_voices) != len(set(assigned_voices)):
            print("⚠️  Warning: Some speakers have duplicate voices, using alternative assignment")
            print(f"Original assignment: {voice_mapping}")
            # Use alternative method for unique assignment
            voice_mapping = self._get_unique_voice_assignment(speaker_profiles)
            print(f"✅ Corrected assignment: {voice_mapping}")
        else:
            print(f"✅ All speakers assigned unique voices: {voice_mapping}")
        
        return voice_mapping
    
    def _get_unique_voice_assignment(self, speaker_profiles: Dict[str, SpeakerProfile]) -> Dict[str, str]:
        """
        Alternative voice assignment method that ensures uniqueness even with many speakers.
        Uses the provided voice list to assign unique voices.
        """
        voice_mapping = {}
        
        # Available voices from the provided list
        female_voices = [
            "af_heart", "af_alloy", "af_aoede", "af_bella", "af_jessica", 
            "af_kore", "af_nicole", "af_nova", "af_river", "af_sarah", "af_sky"
        ]
        
        male_voices = [
            "am_adam", "am_echo", "am_eric", "am_fenrir", "am_liam", 
            "am_michael", "am_onyx", "am_puck", "am_santa"
        ]
        
        # All voices for fallback
        all_voices = female_voices + male_voices
        
        # Sort speakers for consistent assignment
        sorted_speakers = sorted(speaker_profiles.items())
        
        # Assign voices ensuring uniqueness
        for i, (speaker, profile) in enumerate(sorted_speakers):
            # Try to assign a voice that matches gender preference
            preferred_voices = []
            
            if profile.gender == "male":
                preferred_voices = male_voices
            elif profile.gender == "female":
                preferred_voices = female_voices
            else:
                preferred_voices = female_voices + male_voices  # Prefer female first for neutral
            
            # Find first available voice from preferred list
            assigned_voice = None
            for voice in preferred_voices:
                if voice not in voice_mapping.values():
                    assigned_voice = voice
                    break
            
            # If no preferred voice available, use any available voice
            if not assigned_voice:
                for voice in all_voices:
                    if voice not in voice_mapping.values():
                        assigned_voice = voice
                        break
            
            # If still no voice available, use index-based assignment
            if not assigned_voice:
                assigned_voice = all_voices[i % len(all_voices)]
            
            voice_mapping[speaker] = assigned_voice
        
        return voice_mapping
    
    def analyze_podcast_speakers(self, podcast_segments: List[Dict]) -> Dict:
        """
        Analyze all speakers in a podcast and return comprehensive analysis.
        
        Args:
            podcast_segments: List of podcast segments with speaker_segments
            
        Returns:
            Dictionary with speaker analysis and voice mapping
        """
        # Collect all speaker segments
        all_speaker_segments = []
        for segment in podcast_segments:
            speaker_segments = segment.get('speaker_segments', [])
            all_speaker_segments.extend(speaker_segments)
        
        # Analyze speakers
        speaker_profiles = self.analyze_speaker_gender(all_speaker_segments)
        
        # Generate voice mapping
        voice_mapping = self.get_voice_mapping(speaker_profiles)
        
        # Create summary
        analysis_summary = {
            "speaker_profiles": {
                speaker: {
                    "gender": profile.gender,
                    "confidence": profile.confidence,
                    "characteristics": profile.characteristics,
                    "suggested_voice": profile.suggested_voice
                }
                for speaker, profile in speaker_profiles.items()
            },
            "voice_mapping": voice_mapping,
            "total_speakers": len(speaker_profiles),
            "gender_distribution": self._get_gender_distribution(speaker_profiles)
        }
        
        return analysis_summary
    
    def _get_gender_distribution(self, speaker_profiles: Dict[str, SpeakerProfile]) -> Dict[str, int]:
        """Get gender distribution of speakers"""
        distribution = {"male": 0, "female": 0}
        
        for profile in speaker_profiles.values():
            if profile.gender in distribution:
                distribution[profile.gender] += 1
            else:
                # If somehow neutral gets through, count as female
                distribution["female"] += 1
        
        return distribution
    
    def print_analysis_report(self, analysis: Dict):
        """Print a formatted analysis report"""
        print("\n🎭 Speaker Analysis Report")
        print("=" * 40)
        
        profiles = analysis['speaker_profiles']
        voice_mapping = analysis['voice_mapping']
        
        for speaker, profile_data in profiles.items():
            print(f"\n{speaker}:")
            print(f"  Gender: {profile_data['gender']} (confidence: {profile_data['confidence']:.2f})")
            print(f"  Characteristics: {', '.join(profile_data['characteristics'])}")
            print(f"  Assigned Voice: {voice_mapping[speaker]}")
        
        print(f"\nGender Distribution:")
        for gender, count in analysis['gender_distribution'].items():
            print(f"  {gender.title()}: {count}")
        
        print(f"\nTotal Speakers: {analysis['total_speakers']}")
