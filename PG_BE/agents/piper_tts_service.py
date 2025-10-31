import os
import soundfile as sf
from typing import List, Dict, Optional
from dataclasses import dataclass
from agents.speaker_partitioner import SpeakerSegment
import logging
import subprocess
import tempfile
import json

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

class PiperTTSService:
    """
    Text-to-Speech service using Piper TTS.
    Generates audio files for speaker segments and combines them.
    """
    
    def __init__(self, output_dir: str = "audio_output", voice_mapping: Dict[str, str] = None, tone: str = "neutral"):
        """
        Initialize Piper TTS service.
        
        Args:
            output_dir: Directory to save audio files
            voice_mapping: Dictionary mapping speaker names to voice names
            tone: Tone for the speech (neutral, funny, angry, serious, etc.)
        """
        self.output_dir = output_dir
        self.tone = tone
        self.ensure_output_dir()
        
        # Load voice configuration
        self.voice_config = self._load_voice_config()
        
        # Voice mapping for different speakers
        self.voice_mapping = voice_mapping or self.voice_config.get('voice_mapping', {
            'Speaker1': 'en_US-lessac-medium',  # Female, clear and natural
            'Speaker2': 'en_US-arctic-medium',   # Male, arctic accent
            'Speaker3': 'en_US-joe-medium',      # Male, joe voice
        })
        
        # Get available voices from downloaded models
        self.models_dir = self._setup_models_directory()
        self.available_voices = self._get_available_voices()
        
        # Initialize Piper TTS
        self.piper_path = self._find_piper_executable()
        
        logger.info("Piper TTS service initialized successfully")
        logger.info(f"Using voices directory: {self.models_dir}")
        logger.info(f"Available voices: {len(self.available_voices)}")
    
    def _find_piper_executable(self) -> str:
        """Find Piper TTS executable"""
        try:
            # Use Python API instead of command line
            import piper
            return 'python_api'
        except ImportError as e:
            logger.error(f"Failed to import Piper: {e}")
            raise ImportError("Piper TTS not available. Please install with: pip install piper-tts")
    
    def _load_voice_config(self) -> Dict:
        """Load voice configuration from JSON file"""
        config_path = os.path.join(os.path.dirname(__file__), "..", "voice_config.json")
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
            return config.get('voice_settings', {})
        except Exception as e:
            logger.warning(f"Failed to load voice config: {e}")
            return {}
    
    def _setup_models_directory(self) -> str:
        """Setup models directory - use local voices folder"""
        # First try local voices directory
        local_voices_dir = os.path.join(os.path.dirname(__file__), "..", "voices")
        if os.path.exists(local_voices_dir):
            logger.info(f"Using local voices directory: {local_voices_dir}")
            return local_voices_dir
        
        # Fallback to default Piper directory
        models_dir = os.path.join(os.path.expanduser("~"), ".local", "share", "piper", "models")
        os.makedirs(models_dir, exist_ok=True)
        logger.info(f"Using default Piper models directory: {models_dir}")
        return models_dir
    
    def _get_available_voices(self) -> List[str]:
        """Get list of available voices from downloaded models"""
        available_voices = []
        
        try:
            # Scan the models directory for .onnx files
            for file in os.listdir(self.models_dir):
                if file.endswith('.onnx'):
                    voice_name = file.replace('.onnx', '')
                    # Check if config file also exists
                    config_file = os.path.join(self.models_dir, f"{voice_name}.onnx.json")
                    if os.path.exists(config_file):
                        available_voices.append(voice_name)
            
            # Sort voices by name
            available_voices.sort()
            
            logger.info(f"Found {len(available_voices)} available voice models")
            
        except Exception as e:
            logger.error(f"Error scanning for available voices: {e}")
            # Fallback to default voices
            available_voices = [
                'en_US-lessac-medium',
                'en_US-arctic-medium', 
                'en_US-joe-medium',
                'en_US-ryan-medium'
            ]
        
        return available_voices
    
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
            voice: Piper voice name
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
        Generate audio for a single speaker segment using Piper TTS.
        
        Args:
            speaker_segment: SpeakerSegment object
            
        Returns:
            AudioSegment object with audio file path
        """
        # Clean the text to prevent TTS issues
        cleaned_text = self.clean_text_for_tts(speaker_segment.text)
        
        # Create filename
        filename = f"segment_{speaker_segment.segment_index}_speaker_{speaker_segment.speaker_index}_{speaker_segment.speaker}.wav"
        filepath = os.path.join(self.output_dir, filename)
        
        # Always generate fresh audio to avoid issues with old files
        if os.path.exists(filepath):
            logger.info(f"Removing existing audio file for {speaker_segment.speaker}: {filename}")
            try:
                os.remove(filepath)
            except Exception as e:
                logger.warning(f"Failed to remove existing audio file {filepath}: {e}")
        
        try:
            # Get voice for speaker
            voice = self.voice_mapping.get(speaker_segment.speaker, 'en_US-lessac-medium')
            
            # Validate voice is in available voices
            if voice not in self.available_voices:
                logger.warning(f"Voice '{voice}' not in available voices, trying to find fallback")
                
                # Try to find a voice in the same language
                language_prefix = voice.split('_')[0] if '_' in voice else 'en'
                fallback_voice = None
                
                # Look for voices with the same language prefix
                for available_voice in self.available_voices:
                    if available_voice.startswith(language_prefix + '_'):
                        fallback_voice = available_voice
                        break
                
                # If no language-specific voice found, use first available voice
                if not fallback_voice and self.available_voices:
                    fallback_voice = self.available_voices[0]
                
                if fallback_voice:
                    logger.info(f"Using fallback voice '{fallback_voice}' for {speaker_segment.speaker}")
                    voice = fallback_voice
                else:
                    logger.error("No fallback voice available!")
                    voice = 'en_US-lessac-medium'
            
            # Generate audio using Piper TTS
            audio_data, sample_rate = self._generate_audio_with_piper(cleaned_text, voice)
            
            # Save audio file
            sf.write(filepath, audio_data, sample_rate)
            
            # Calculate duration
            duration = len(audio_data) / sample_rate
            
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
    
    def _generate_audio_with_piper(self, text: str, voice: str) -> tuple:
        """
        Generate audio using Piper TTS Python API.
        
        Args:
            text: Text to convert to speech
            voice: Voice model to use
            
        Returns:
            Tuple of (audio_data, sample_rate)
        """
        try:
            import piper
            import numpy as np
            from pathlib import Path
            
            # Model path
            model_path = os.path.join(self.models_dir, f"{voice}.onnx")
            config_path = os.path.join(self.models_dir, f"{voice}.onnx.json")
            
            # Check if model exists, if not try to find a language-specific fallback
            if not os.path.exists(model_path):
                logger.warning(f"Model {voice} not found, trying to find language-specific fallback")
                
                # Extract language prefix from the requested voice
                language_prefix = voice.split('_')[0] if '_' in voice else 'en'
                
                # Look for any voice with the same language prefix
                fallback_model = None
                fallback_config = None
                
                for available_voice in self.available_voices:
                    if available_voice.startswith(language_prefix + '_'):
                        fallback_model = os.path.join(self.models_dir, f"{available_voice}.onnx")
                        fallback_config = os.path.join(self.models_dir, f"{available_voice}.onnx.json")
                        if os.path.exists(fallback_model) and os.path.exists(fallback_config):
                            logger.info(f"Using language-specific fallback: {available_voice}")
                            model_path = fallback_model
                            config_path = fallback_config
                            break
                
                # If no language-specific voice found, use first available voice
                if not os.path.exists(model_path):
                    if self.available_voices:
                        fallback_voice = self.available_voices[0]
                        model_path = os.path.join(self.models_dir, f"{fallback_voice}.onnx")
                        config_path = os.path.join(self.models_dir, f"{fallback_voice}.onnx.json")
                        logger.warning(f"No language-specific voice found, using first available: {fallback_voice}")
                    else:
                        raise Exception("No valid Piper models found")
            
            # Load voice using Piper Python API
            voice_obj = piper.PiperVoice.load(model_path, config_path)
            
            # Synthesize audio
            audio_chunks = []
            for audio_chunk in voice_obj.synthesize(text):
                audio_chunks.append(audio_chunk.audio_float_array)
            
            # Combine audio chunks
            if not audio_chunks:
                raise Exception("No audio generated")
            
            # Concatenate audio chunks
            combined_audio = np.concatenate(audio_chunks)
            
            # Get sample rate from first chunk
            sample_rate = voice_obj.config.sample_rate
            
            return combined_audio, sample_rate
            
        except Exception as e:
            logger.error(f"Error generating audio with Piper: {e}")
            raise
    
    def clean_text_for_tts(self, text: str) -> str:
        """
        Clean text to prevent TTS issues and apply tone modifications.
        
        Args:
            text: Raw text to clean
            
        Returns:
            Cleaned text with tone modifications
        """
        if not text:
            return ""
        
        import re
        
        # Remove only control characters (keep Unicode characters for non-English languages)
        # \x00-\x1F are control characters, \x7F-\x9F are extended control characters
        text = re.sub(r'[\x00-\x1F\x7F-\x9F]', '', text)
        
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
                silence = np.zeros(int(0.5 * 22050))  # 22050 Hz sample rate (Piper default)
                combined_audio = np.concatenate([combined_audio, silence])
            
            # Save combined audio
            output_path = os.path.join(self.output_dir, output_filename)
            sf.write(output_path, combined_audio, 22050)  # Piper default sample rate
            
            total_duration = len(combined_audio) / 22050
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
