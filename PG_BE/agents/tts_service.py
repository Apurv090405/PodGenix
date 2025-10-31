import os
import soundfile as sf
from typing import List, Dict, Optional
from dataclasses import dataclass
from agents.speaker_partitioner import SpeakerSegment
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class AudioSegment:
    """Represents an audio segment with metadata"""
    speaker: str
    text: str
    audio_file: str
    duration: float
    segment_index: int
    speaker_index: int

class TTSService:
    """
    Text-to-Speech service using Kokoro TTS.
    Generates audio files for speaker segments and combines them.
    """
    
    def __init__(self, output_dir: str = "audio_output", voice_mapping: Dict[str, str] = None, tone: str = "neutral"):
        """
        Initialize TTS service.
        
        Args:
            output_dir: Directory to save audio files
            voice_mapping: Dictionary mapping speaker names to voice names
            tone: Tone for the speech (neutral, funny, angry, serious, etc.)
        """
        self.output_dir = output_dir
        self.tone = tone
        self.ensure_output_dir()
        
        # Voice mapping for different speakers (can be updated based on gender analysis)
        self.voice_mapping = voice_mapping or {
            'Speaker1': 'af_heart',  # Default voice for Speaker1
            'Speaker2': 'af_heart',  # Default voice for Speaker2  
            'Speaker3': 'af_heart',  # Default voice for Speaker3
        }
        
        # Available voices for selection
        self.available_voices = [
            'af_heart',    # Female, warm
            'am_adam',     # Male, deep
            'af_alloy',    # Female, clear
            'am_echo',     # Male, smooth
            'af_fable',    # Female, expressive
            'am_nova',     # Male, energetic
            'af_onyx',     # Female, professional
            'am_shimmer'   # Male, friendly
        ]
        
        # Initialize Kokoro pipeline
        try:
            from kokoro import KPipeline
            # Use 'a' for American English (as shown in the error message)
            self.pipeline = KPipeline(lang_code='a')
            logger.info("Kokoro TTS pipeline initialized successfully")
        except ImportError as e:
            logger.error(f"Failed to import Kokoro: {e}")
            raise ImportError("Kokoro TTS not available. Please install with: pip install kokoro>=0.9.2")
        except Exception as e:
            logger.error(f"Failed to initialize Kokoro pipeline: {e}")
            # Try with British English as fallback
            try:
                self.pipeline = KPipeline(lang_code='b')
                logger.info("Kokoro TTS pipeline initialized with British English")
            except Exception as e2:
                logger.error(f"Failed to initialize Kokoro with British English: {e2}")
                raise
    
    def ensure_output_dir(self):
        """Ensure output directory exists"""
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            logger.info(f"Created output directory: {self.output_dir}")
    
    def get_available_voices(self) -> List[str]:
        """Get list of available voices for selection"""
        return self.available_voices.copy()
    
    def get_available_tones(self) -> List[str]:
        """Get list of available tones for selection"""
        return ['neutral', 'funny', 'angry', 'serious', 'excited', 'calm', 'dramatic', 'friendly']
    
    def set_voice_for_speaker(self, speaker: str, voice: str):
        """
        Set voice for a specific speaker.
        
        Args:
            speaker: Speaker name (e.g., 'Speaker1')
            voice: Kokoro voice name
        """
        self.voice_mapping[speaker] = voice
        logger.info(f"Set voice '{voice}' for {speaker}")
    
    def update_voice_mapping(self, voice_mapping: Dict[str, str]):
        """
        Update the entire voice mapping based on gender analysis.
        
        Args:
            voice_mapping: Dictionary mapping speaker names to voice names
        """
        self.voice_mapping.update(voice_mapping)
        logger.info(f"Updated voice mapping for {len(voice_mapping)} speakers")
        
        # Log the new mapping
        for speaker, voice in voice_mapping.items():
            logger.info(f"  {speaker} -> {voice}")
    
    def generate_audio_for_segment(self, speaker_segment: SpeakerSegment) -> AudioSegment:
        """
        Generate audio for a single speaker segment.
        
        Args:
            speaker_segment: SpeakerSegment object
            
        Returns:
            AudioSegment object with audio file path
        """
        # Clean the text to prevent phonemizer issues
        cleaned_text = self.clean_text_for_tts(speaker_segment.text)
        
        # Create filename
        filename = f"segment_{speaker_segment.segment_index}_speaker_{speaker_segment.speaker_index}_{speaker_segment.speaker}.wav"
        filepath = os.path.join(self.output_dir, filename)
        
        # Check if audio file already exists to avoid duplicate generation
        if os.path.exists(filepath):
            logger.info(f"Audio file already exists for {speaker_segment.speaker}: {filename}, skipping generation")
            # Load existing audio file to get duration
            try:
                audio_data, sample_rate = sf.read(filepath)
                duration = len(audio_data) / sample_rate
                return AudioSegment(
                    speaker=speaker_segment.speaker,
                    text=speaker_segment.text,
                    audio_file=filepath,
                    duration=duration,
                    segment_index=speaker_segment.segment_index,
                    speaker_index=speaker_segment.speaker_index
                )
            except Exception as e:
                logger.warning(f"Failed to load existing audio file {filepath}: {e}, regenerating...")
        
        # Available fallback voices that are more likely to work
        fallback_voices = ['af_heart', 'am_adam', 'af_alloy', 'am_echo']
        
        try:
            # Get voice for speaker
            voice = self.voice_mapping.get(speaker_segment.speaker, 'af_heart')
            
            # Try to generate audio with the assigned voice
            try:
                generator = self.pipeline(cleaned_text, voice=voice)
            except Exception as voice_error:
                logger.warning(f"Failed to use voice '{voice}' for {speaker_segment.speaker}: {voice_error}")
                # Try fallback voices
                for fallback_voice in fallback_voices:
                    try:
                        logger.info(f"Trying fallback voice '{fallback_voice}' for {speaker_segment.speaker}")
                        generator = self.pipeline(cleaned_text, voice=fallback_voice)
                        voice = fallback_voice  # Update the voice used
                        break
                    except Exception as fallback_error:
                        logger.warning(f"Fallback voice '{fallback_voice}' also failed: {fallback_error}")
                        continue
                else:
                    # If all fallback voices fail, try without specifying voice
                    logger.info(f"Trying without voice specification for {speaker_segment.speaker}")
                    generator = self.pipeline(cleaned_text)
                    voice = "default"
            
            # Collect all audio chunks
            audio_chunks = []
            for i, (gs, ps, audio) in enumerate(generator):
                audio_chunks.append(audio)
                logger.debug(f"Generated audio chunk {i+1} for {speaker_segment.speaker}")
            
            # Combine audio chunks
            if not audio_chunks:
                raise ValueError("No audio generated")
            
            # Concatenate audio chunks
            import numpy as np
            combined_audio = np.concatenate(audio_chunks)
            
            # Save audio file
            sf.write(filepath, combined_audio, 24000)
            
            # Calculate duration
            duration = len(combined_audio) / 24000  # 24000 Hz sample rate
            
            logger.info(f"Generated audio for {speaker_segment.speaker}: {filename} ({duration:.2f}s) using voice '{voice}'")
            
            return AudioSegment(
                speaker=speaker_segment.speaker,
                text=speaker_segment.text,
                audio_file=filepath,
                duration=duration,
                segment_index=speaker_segment.segment_index,
                speaker_index=speaker_segment.speaker_index
            )
            
        except Exception as e:
            logger.error(f"Failed to generate audio for {speaker_segment.speaker}: {e}")
            raise
    
    def clean_text_for_tts(self, text: str) -> str:
        """
        Clean text to prevent TTS/phonemizer issues and apply tone modifications.
        
        Args:
            text: Raw text to clean
            
        Returns:
            Cleaned text with tone modifications
        """
        if not text:
            return ""
        
        import re
        
        # Remove any non-printable characters
        text = re.sub(r'[^\x20-\x7E]', '', text)
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove any speaker labels that might have been left in
        text = re.sub(r'^Speaker\d+:\s*', '', text, flags=re.MULTILINE)
        
        # Remove any empty lines
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        
        # Join lines with proper spacing
        cleaned_text = ' '.join(lines)
        
        # Apply tone-based modifications
        cleaned_text = self._apply_tone_modifications(cleaned_text)
        
        # Ensure the text is not empty
        if not cleaned_text.strip():
            cleaned_text = "Hello, this is a placeholder text."
        
        return cleaned_text.strip()
    
    def _apply_tone_modifications(self, text: str) -> str:
        """
        Apply tone-based modifications to the text.
        
        Args:
            text: Text to modify
            
        Returns:
            Modified text based on tone
        """
        if self.tone == "funny":
            # Add some light-hearted modifications
            text = text.replace("!", "! 😄")
            text = text.replace("?", "? 🤔")
        elif self.tone == "angry":
            # Add emphasis for angry tone
            text = text.replace("!", "! 😠")
            text = text.replace("very", "VERY")
            text = text.replace("really", "REALLY")
        elif self.tone == "serious":
            # Keep text formal and serious
            text = text.replace("!", ".")
            text = text.replace("?", ".")
        elif self.tone == "excited":
            # Add excitement markers
            text = text.replace("!", "! 🎉")
            text = text.replace("amazing", "AMAZING")
            text = text.replace("incredible", "INCREDIBLE")
        elif self.tone == "calm":
            # Soften the text
            text = text.replace("!", ".")
            text = text.replace("?", ".")
        elif self.tone == "dramatic":
            # Add dramatic emphasis
            text = text.replace("!", "! ✨")
            text = text.replace("?", "? ✨")
        elif self.tone == "friendly":
            # Add friendly markers
            text = text.replace("!", "! 😊")
            text = text.replace("?", "? 😊")
        
        return text
    
    def generate_audio_for_podcast(self, partitioned_segments: List[Dict]) -> List[Dict]:
        """
        Generate audio for all segments in a podcast.
        
        Args:
            partitioned_segments: List of partitioned segments with speaker_segments
            
        Returns:
            List of segments with audio information added
        """
        audio_segments = []
        
        for segment in partitioned_segments:
            segment_type = segment.get('type', 'unknown')
            overview = segment.get('overview', 'No overview')
            
            logger.info(f"Generating audio for {segment_type} segment: {overview}")
            
            # Create a copy of the segment
            audio_segment = segment.copy()
            audio_segment['audio_segments'] = []
            
            speaker_segments = segment.get('speaker_segments', [])
            
            for speaker_seg_data in speaker_segments:
                # Convert dict to SpeakerSegment object
                speaker_segment = SpeakerSegment(
                    speaker=speaker_seg_data['speaker'],
                    text=speaker_seg_data['text'],
                    segment_index=speaker_seg_data['segment_index'],
                    speaker_index=speaker_seg_data['speaker_index']
                )
                
                try:
                    # Generate audio
                    audio_segment_obj = self.generate_audio_for_segment(speaker_segment)
                    
                    # Add to segment
                    audio_segment['audio_segments'].append({
                        'speaker': audio_segment_obj.speaker,
                        'text': audio_segment_obj.text,
                        'audio_file': audio_segment_obj.audio_file,
                        'duration': audio_segment_obj.duration,
                        'segment_index': audio_segment_obj.segment_index,
                        'speaker_index': audio_segment_obj.speaker_index
                    })
                    
                except Exception as e:
                    logger.error(f"Failed to generate audio for {speaker_segment.speaker}: {e}")
                    # Add placeholder for failed audio
                    audio_segment['audio_segments'].append({
                        'speaker': speaker_segment.speaker,
                        'text': speaker_segment.text,
                        'audio_file': None,
                        'duration': 0.0,
                        'segment_index': speaker_segment.segment_index,
                        'speaker_index': speaker_segment.speaker_index,
                        'error': str(e)
                    })
            
            # Calculate total duration for this segment
            total_duration = sum(audio_seg.get('duration', 0) for audio_seg in audio_segment['audio_segments'])
            audio_segment['total_audio_duration'] = total_duration
            
            audio_segments.append(audio_segment)
        
        return audio_segments
    
    def combine_audio_segments(self, audio_segments: List[Dict], output_filename: str = "complete_podcast.wav") -> str:
        """
        Combine all audio segments into a single podcast file.
        
        Args:
            audio_segments: List of segments with audio information
            output_filename: Name of the output file
            
        Returns:
            Path to the combined audio file
        """
        try:
            import numpy as np
            
            combined_audio = np.array([])
            
            for segment in audio_segments:
                segment_audio = np.array([])
                
                for audio_seg in segment.get('audio_segments', []):
                    audio_file = audio_seg.get('audio_file')
                    if audio_file and os.path.exists(audio_file):
                        # Load audio file
                        audio_data, sample_rate = sf.read(audio_file)
                        segment_audio = np.concatenate([segment_audio, audio_data])
                    else:
                        logger.warning(f"Audio file not found: {audio_file}")
                
                # Add segment to combined audio
                combined_audio = np.concatenate([combined_audio, segment_audio])
                
                # Add small silence between segments (0.5 seconds)
                silence = np.zeros(int(0.5 * 24000))  # 24000 Hz sample rate
                combined_audio = np.concatenate([combined_audio, silence])
            
            # Save combined audio
            output_path = os.path.join(self.output_dir, output_filename)
            sf.write(output_path, combined_audio, 24000)
            
            total_duration = len(combined_audio) / 24000
            logger.info(f"Combined podcast saved: {output_path} ({total_duration:.2f}s)")
            
            return output_path
            
        except Exception as e:
            logger.error(f"Failed to combine audio segments: {e}")
            raise
    
    def get_audio_statistics(self, audio_segments: List[Dict]) -> Dict:
        """
        Get statistics about the generated audio.
        
        Args:
            audio_segments: List of segments with audio information
            
        Returns:
            Dictionary with audio statistics
        """
        total_duration = 0
        speaker_durations = {}
        successful_segments = 0
        failed_segments = 0
        
        for segment in audio_segments:
            for audio_seg in segment.get('audio_segments', []):
                speaker = audio_seg['speaker']
                duration = audio_seg.get('duration', 0)
                
                if audio_seg.get('audio_file'):
                    successful_segments += 1
                    total_duration += duration
                    speaker_durations[speaker] = speaker_durations.get(speaker, 0) + duration
                else:
                    failed_segments += 1
        
        return {
            'total_duration_seconds': total_duration,
            'total_duration_minutes': total_duration / 60,
            'successful_segments': successful_segments,
            'failed_segments': failed_segments,
            'speaker_durations': speaker_durations,
            'total_segments': len(audio_segments)
        }
