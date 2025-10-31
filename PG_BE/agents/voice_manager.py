#!/usr/bin/env python3
"""
Dynamic Voice Manager for Piper TTS

This module manages voice selection dynamically based on downloaded voices
and provides proper language mapping for users.
"""

import os
import json
import logging
from typing import Dict, List, Optional, Tuple
from pathlib import Path

logger = logging.getLogger(__name__)

class VoiceManager:
    """
    Manages voice selection dynamically from downloaded voices folder.
    """
    
    def __init__(self, voices_dir: str = "voices"):
        """
        Initialize the voice manager.
        
        Args:
            voices_dir: Directory containing downloaded voice models
        """
        self.voices_dir = voices_dir
        self.available_voices = self._scan_available_voices()
        self.language_mapping = self._create_language_mapping()
        
        logger.info(f"VoiceManager initialized with {len(self.available_voices)} voices")
        logger.info(f"Available languages: {list(self.language_mapping.keys())}")
    
    def _scan_available_voices(self) -> Dict[str, Dict]:
        """
        Scan the voices directory for available voice models.
        
        Returns:
            Dictionary mapping voice names to their metadata
        """
        voices = {}
        
        if not os.path.exists(self.voices_dir):
            logger.warning(f"Voices directory {self.voices_dir} does not exist")
            return voices
        
        try:
            for file in os.listdir(self.voices_dir):
                if file.endswith('.onnx'):
                    voice_name = file.replace('.onnx', '')
                    config_file = os.path.join(self.voices_dir, f"{voice_name}.onnx.json")
                    
                    if os.path.exists(config_file):
                        # Parse voice metadata
                        voice_info = self._parse_voice_metadata(voice_name, config_file)
                        voices[voice_name] = voice_info
                        
            logger.info(f"Found {len(voices)} available voice models")
            
        except Exception as e:
            logger.error(f"Error scanning voices directory: {e}")
        
        return voices
    
    def _parse_voice_metadata(self, voice_name: str, config_file: str) -> Dict:
        """
        Parse voice metadata from config file.
        
        Args:
            voice_name: Name of the voice
            config_file: Path to the config file
            
        Returns:
            Dictionary with voice metadata
        """
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)
            
            # Extract language and gender from voice name
            language, gender = self._extract_language_gender(voice_name)
            
            return {
                'name': voice_name,
                'language': language,
                'gender': gender,
                'description': self._generate_description(voice_name, language, gender),
                'config': config,
                'file_path': os.path.join(self.voices_dir, f"{voice_name}.onnx"),
                'config_path': config_file
            }
            
        except Exception as e:
            logger.error(f"Error parsing voice metadata for {voice_name}: {e}")
            return {
                'name': voice_name,
                'language': 'unknown',
                'gender': 'unknown',
                'description': f"Voice: {voice_name}",
                'config': {},
                'file_path': os.path.join(self.voices_dir, f"{voice_name}.onnx"),
                'config_path': config_file
            }
    
    def _extract_language_gender(self, voice_name: str) -> Tuple[str, str]:
        """
        Extract language and gender from voice name.
        
        Args:
            voice_name: Voice name like 'en_US-lessac-medium'
            
        Returns:
            Tuple of (language_code, gender)
        """
        try:
            # Parse voice name format: language_REGION-voice-quality
            parts = voice_name.split('-')
            if len(parts) >= 2:
                lang_region = parts[0]  # e.g., 'en_US'
                voice_part = parts[1]   # e.g., 'lessac'
                
                # Extract language code
                language = lang_region.split('_')[0].lower()
                
                # Determine gender based on voice name patterns
                gender = self._determine_gender(voice_part, language)
                
                return language, gender
            else:
                return 'unknown', 'unknown'
                
        except Exception as e:
            logger.error(f"Error extracting language/gender from {voice_name}: {e}")
            return 'unknown', 'unknown'
    
    def _determine_gender(self, voice_part: str, language: str) -> str:
        """
        Determine gender based on voice name patterns.
        
        Args:
            voice_part: The voice part of the name
            language: Language code
            
        Returns:
            Gender ('male', 'female', or 'unknown')
        """
        # Common patterns for female voices
        female_patterns = [
            'amy', 'kathleen', 'kristin', 'alba', 'aru', 'cori', 'jenny', 
            'semaine', 'southern_english_female', 'rapunzelina', 'paola',
            'nathalie', 'lisa', 'maya', 'padmavathi', 'lada', 'huayan',
            'nanami', 'kss', 'priyamvada', 'anna', 'berta', 'salka', 'ugla',
            'natia', 'raya', 'marylux', 'meera', 'hfc_female', 'lessac'
        ]
        
        # Common patterns for male voices
        male_patterns = [
            'joe', 'ryan', 'danny', 'bryce', 'john', 'kusal', 'norman',
            'sam', 'alan', 'northern_english_male', 'daniela', 'claude',
            'ald', 'carlfm', 'davefx', 'sharvard', 'gilles', 'siwis',
            'upmc', 'tom', 'thorsten', 'karlsson', 'kerstin', 'eva_k',
            'mls', 'pavoque', 'ramona', 'riccardo', 'faber', 'cadu',
            'edresson', 'jeff', 'mihai', 'denis', 'dmitri',
            'irina', 'ruslan', 'lili', 'artur', 'serbski_institut',
            'nst', 'lanfrica', 'venkatesh', 'dfki', 'fahrettin', 'fettah',
            'ukrainian_tts', 'vais1000', 'vivos', 'darkman', 'gosia',
            'mc_speech', 'mls_6892', 'chitwan', 'google', 'rdh', 'pim',
            'ronnie', 'pratham', 'rohan', 'arctic', 'hfc_male', 'madhur',
            'hassan', 'amir', 'ganji', 'gyro', 'harri', 'imre', 'bui',
            'steinn', 'arjun', 'aivars', 'kareem'
        ]
        
        voice_lower = voice_part.lower()
        
        for pattern in female_patterns:
            if pattern in voice_lower:
                return 'female'
        
        for pattern in male_patterns:
            if pattern in voice_lower:
                return 'male'
        
        # Default to unknown if no pattern matches
        return 'unknown'
    
    def _generate_description(self, voice_name: str, language: str, gender: str) -> str:
        """
        Generate a human-readable description for the voice.
        
        Args:
            voice_name: Voice name
            language: Language code
            gender: Gender
            
        Returns:
            Description string
        """
        language_names = {
            'en': 'English', 'es': 'Spanish', 'fr': 'French', 'de': 'German',
            'it': 'Italian', 'pt': 'Portuguese', 'nl': 'Dutch', 'ru': 'Russian',
            'zh': 'Chinese', 'ja': 'Japanese', 'ko': 'Korean', 'ar': 'Arabic',
            'hi': 'Hindi', 'tr': 'Turkish', 'pl': 'Polish', 'sv': 'Swedish',
            'nb': 'Norwegian', 'da': 'Danish', 'fi': 'Finnish', 'cs': 'Czech',
            'hu': 'Hungarian', 'ro': 'Romanian', 'bg': 'Bulgarian', 'hr': 'Croatian',
            'sr': 'Serbian', 'uk': 'Ukrainian', 'el': 'Greek', 'he': 'Hebrew',
            'th': 'Thai', 'vi': 'Vietnamese', 'id': 'Indonesian', 'ms': 'Malay',
            'tl': 'Filipino', 'bn': 'Bengali', 'ta': 'Tamil', 'te': 'Telugu',
            'mr': 'Marathi', 'gu': 'Gujarati', 'pa': 'Punjabi', 'kn': 'Kannada',
            'ml': 'Malayalam', 'or': 'Odia', 'as': 'Assamese', 'ne': 'Nepali',
            'si': 'Sinhala', 'my': 'Burmese', 'km': 'Khmer', 'lo': 'Lao',
            'mn': 'Mongolian', 'kk': 'Kazakh', 'uz': 'Uzbek', 'ky': 'Kyrgyz',
            'tg': 'Tajik', 'tk': 'Turkmen', 'az': 'Azerbaijani', 'ka': 'Georgian',
            'hy': 'Armenian', 'am': 'Amharic', 'sw': 'Swahili', 'yo': 'Yoruba',
            'ig': 'Igbo', 'ha': 'Hausa', 'zu': 'Zulu', 'af': 'Afrikaans',
            'xh': 'Xhosa', 'sn': 'Shona', 'mg': 'Malagasy', 'so': 'Somali',
            'om': 'Oromo', 'ti': 'Tigrinya', 'wo': 'Wolof', 'bm': 'Bambara',
            'ff': 'Fulani', 'tw': 'Twi', 'ee': 'Ewe', 'gaa': 'Ga',
            'dag': 'Dagbani', 'ak': 'Akan', 'fon': 'Fon', 'ca': 'Catalan',
            'cy': 'Welsh', 'is': 'Icelandic', 'lv': 'Latvian', 'lt': 'Lithuanian',
            'et': 'Estonian', 'sk': 'Slovak', 'sl': 'Slovenian', 'mk': 'Macedonian',
            'sq': 'Albanian', 'mt': 'Maltese', 'eu': 'Basque', 'gl': 'Galician',
            'fa': 'Persian', 'ur': 'Urdu', 'sd': 'Sindhi', 'ps': 'Pashto',
            'ku': 'Kurdish', 'dv': 'Dhivehi', 'si': 'Sinhala'
        }
        
        lang_name = language_names.get(language, language.upper())
        gender_name = gender.title() if gender != 'unknown' else 'Unknown'
        
        return f"{gender_name} {lang_name} voice"
    
    def _create_language_mapping(self) -> Dict[str, List[str]]:
        """
        Create language mapping from available voices.
        
        Returns:
            Dictionary mapping language codes to available voices
        """
        language_mapping = {}
        
        for voice_name, voice_info in self.available_voices.items():
            language = voice_info['language']
            if language not in language_mapping:
                language_mapping[language] = []
            language_mapping[language].append(voice_name)
        
        # Sort voices within each language
        for language in language_mapping:
            language_mapping[language].sort()
        
        return language_mapping
    
    def get_voices_for_language(self, language: str, num_speakers: int = 1) -> List[str]:
        """
        Get voices for a specific language with gender diversity.
        
        Args:
            language: Language code
            num_speakers: Number of speakers needed
            
        Returns:
            List of voice names for the language
        """
        if language not in self.language_mapping:
            logger.warning(f"No voices found for language '{language}', falling back to English")
            language = 'en'
        
        voices = self.language_mapping.get(language, [])
        
        if not voices:
            logger.warning(f"No voices available for language '{language}', using English fallback")
            voices = self.language_mapping.get('en', [])
        
        if not voices:
            logger.error("No voices available at all!")
            return []
        
        # Try to get gender-diverse voices for better speaker distinction
        male_voices = []
        female_voices = []
        unknown_voices = []
        
        for voice_name in voices:
            voice_info = self.available_voices.get(voice_name)
            if voice_info:
                gender = voice_info.get('gender', 'unknown')
                if gender == 'male':
                    male_voices.append(voice_name)
                elif gender == 'female':
                    female_voices.append(voice_name)
                else:
                    unknown_voices.append(voice_name)
        
        # Alternate between male and female voices for better distinction
        result = []
        for i in range(num_speakers):
            if i % 2 == 0 and male_voices:
                # Even numbered speakers (0, 2, 4...) use male voices
                result.append(male_voices[i // 2 % len(male_voices)])
            elif i % 2 == 1 and female_voices:
                # Odd numbered speakers (1, 3, 5...) use female voices
                result.append(female_voices[i // 2 % len(female_voices)])
            elif male_voices:
                # Fallback to male if no female available
                result.append(male_voices[i % len(male_voices)])
            elif female_voices:
                # Fallback to female if no male available
                result.append(female_voices[i % len(female_voices)])
            else:
                # Fallback to any available voice
                result.append(voices[i % len(voices)])
        
        logger.info(f"Selected voices for {num_speakers} speakers in language '{language}': {result}")
        return result
    
    def get_voice_info(self, voice_name: str) -> Optional[Dict]:
        """
        Get information about a specific voice.
        
        Args:
            voice_name: Name of the voice
            
        Returns:
            Voice information dictionary or None if not found
        """
        return self.available_voices.get(voice_name)
    
    def get_available_languages(self) -> List[str]:
        """
        Get list of available languages.
        
        Returns:
            List of language codes
        """
        return sorted(list(self.language_mapping.keys()))
    
    def get_voices_for_preview(self, language: str) -> List[Dict]:
        """
        Get voices for preview with metadata.
        
        Args:
            language: Language code
            
        Returns:
            List of voice dictionaries with metadata for preview
        """
        voices = self.get_voices_for_language(language, 3)  # Get up to 3 voices for preview
        
        preview_voices = []
        for voice_name in voices:
            voice_info = self.get_voice_info(voice_name)
            if voice_info:
                preview_voices.append({
                    'name': voice_name,
                    'display_name': voice_info['description'],
                    'language': voice_info['language'],
                    'gender': voice_info['gender']
                })
        
        return preview_voices
    
    def validate_voice(self, voice_name: str) -> bool:
        """
        Validate if a voice exists and is available.
        
        Args:
            voice_name: Name of the voice
            
        Returns:
            True if voice is available, False otherwise
        """
        return voice_name in self.available_voices
