#!/usr/bin/env python3
"""
Simple Hugging Face ONNX Voice Downloader

This script downloads all available Piper TTS voices from Hugging Face
and saves them in a dedicated folder for one-time use.

Usage:
    python download_huggingface_voices.py
"""

import os
import sys
import logging
import requests
import json
from pathlib import Path
from typing import List, Dict
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import time

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('huggingface_voice_download.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class HuggingFaceVoiceDownloader:
    """
    Simple Hugging Face ONNX voice downloader for Piper TTS.
    """
    
    def __init__(self, voices_dir: str = "voices"):
        """
        Initialize the voice downloader.
        
        Args:
            voices_dir: Directory to store downloaded voice models
        """
        self.voices_dir = voices_dir
        self.ensure_voices_dir()
        
        # Hugging Face repository information
        self.repo_url = "https://huggingface.co/rhasspy/piper-voices"
        self.api_url = "https://huggingface.co/api/repos/rhasspy/piper-voices"
        
        # Download statistics
        self.stats = {
            'total': 0,
            'downloaded': 0,
            'failed': 0,
            'skipped': 0,
            'start_time': time.time()
        }
        
        # Thread lock for statistics
        self.stats_lock = threading.Lock()
        
        logger.info(f"Hugging Face Voice Downloader initialized")
        logger.info(f"Voices directory: {self.voices_dir}")
    
    def ensure_voices_dir(self):
        """Ensure voices directory exists"""
        os.makedirs(self.voices_dir, exist_ok=True)
        logger.info(f"Voices directory ensured: {self.voices_dir}")
    
    def get_available_voices(self) -> List[Dict]:
        """
        Get list of all available voices using Piper's built-in voice list.
        
        Returns:
            List of voice dictionaries with name only
        """
        logger.info("Fetching available voices from Piper...")
        
        try:
            # Get the voices JSON from Piper
            voices_json_url = "https://huggingface.co/rhasspy/piper-voices/resolve/main/voices.json"
            response = requests.get(voices_json_url, timeout=30)
            response.raise_for_status()
            
            voices_data = response.json()
            voices = []
            
            for voice_name, voice_info in voices_data.items():
                voices.append({
                    'name': voice_name,
                    'size': voice_info.get('size', 0)
                })
            
            logger.info(f"Found {len(voices)} available voices")
            return voices
            
        except Exception as e:
            logger.error(f"Failed to fetch voices from Piper: {e}")
            logger.info("Using fallback voice list...")
            return self._get_fallback_voices()
    
    def _get_fallback_voices(self) -> List[Dict]:
        """
        Get fallback list of popular voices from actual Piper voices.
        
        Returns:
            List of fallback voice dictionaries
        """
        fallback_voices = [
            # English voices (US)
            {'name': 'en_US-lessac-medium'},
            {'name': 'en_US-arctic-medium'},
            {'name': 'en_US-joe-medium'},
            {'name': 'en_US-ryan-medium'},
            {'name': 'en_US-danny-low'},
            {'name': 'en_US-kathleen-low'},
            {'name': 'en_US-lessac-low'},
            {'name': 'en_US-lessac-high'},
            {'name': 'en_US-ryan-low'},
            {'name': 'en_US-ryan-high'},
            {'name': 'en_US-amy-medium'},
            {'name': 'en_US-amy-low'},
            {'name': 'en_US-bryce-medium'},
            {'name': 'en_US-hfc_female-medium'},
            {'name': 'en_US-hfc_male-medium'},
            {'name': 'en_US-john-medium'},
            {'name': 'en_US-kristin-medium'},
            {'name': 'en_US-kusal-medium'},
            {'name': 'en_US-l2arctic-medium'},
            {'name': 'en_US-libritts-high'},
            {'name': 'en_US-libritts_r-medium'},
            {'name': 'en_US-ljspeech-high'},
            {'name': 'en_US-ljspeech-medium'},
            {'name': 'en_US-norman-medium'},
            {'name': 'en_US-reza_ibrahim-medium'},
            {'name': 'en_US-sam-medium'},
            
            # English voices (GB)
            {'name': 'en_GB-alan-medium'},
            {'name': 'en_GB-alan-low'},
            {'name': 'en_GB-alba-medium'},
            {'name': 'en_GB-aru-medium'},
            {'name': 'en_GB-cori-high'},
            {'name': 'en_GB-cori-medium'},
            {'name': 'en_GB-jenny_dioco-medium'},
            {'name': 'en_GB-northern_english_male-medium'},
            {'name': 'en_GB-semaine-medium'},
            {'name': 'en_GB-southern_english_female-low'},
            {'name': 'en_GB-vctk-medium'},
            
            # Spanish voices
            {'name': 'es_ES-sharvard-medium'},
            {'name': 'es_ES-davefx-medium'},
            {'name': 'es_MX-claude-high'},
            {'name': 'es_MX-ald-medium'},
            {'name': 'es_AR-daniela-high'},
            {'name': 'es_ES-carlfm-x_low'},
            {'name': 'es_ES-mls_10246-low'},
            {'name': 'es_ES-mls_9972-low'},
            
            # French voices
            {'name': 'fr_FR-siwis-medium'},
            {'name': 'fr_FR-upmc-medium'},
            {'name': 'fr_FR-gilles-low'},
            {'name': 'fr_FR-mls-medium'},
            {'name': 'fr_FR-mls_1840-low'},
            {'name': 'fr_FR-siwis-low'},
            {'name': 'fr_FR-tom-medium'},
            
            # German voices
            {'name': 'de_DE-thorsten-medium'},
            {'name': 'de_DE-thorsten-low'},
            {'name': 'de_DE-thorsten-high'},
            {'name': 'de_DE-eva_k-x_low'},
            {'name': 'de_DE-karlsson-low'},
            {'name': 'de_DE-kerstin-low'},
            {'name': 'de_DE-mls-medium'},
            {'name': 'de_DE-pavoque-low'},
            {'name': 'de_DE-ramona-low'},
            {'name': 'de_DE-thorsten_emotional-medium'},
            
            # Italian voices
            {'name': 'it_IT-paola-medium'},
            {'name': 'it_IT-riccardo-x_low'},
            
            # Portuguese voices
            {'name': 'pt_BR-faber-medium'},
            {'name': 'pt_BR-cadu-medium'},
            {'name': 'pt_BR-edresson-low'},
            {'name': 'pt_BR-jeff-medium'},
            {'name': 'pt_PT-tugão-medium'},
            
            # Dutch voices
            {'name': 'nl_NL-mls-medium'},
            {'name': 'nl_NL-mls_5809-low'},
            {'name': 'nl_NL-mls_7432-low'},
            {'name': 'nl_NL-pim-medium'},
            {'name': 'nl_NL-ronnie-medium'},
            {'name': 'nl_BE-nathalie-medium'},
            {'name': 'nl_BE-nathalie-x_low'},
            {'name': 'nl_BE-rdh-medium'},
            {'name': 'nl_BE-rdh-x_low'},
            
            # Russian voices
            {'name': 'ru_RU-dmitri-medium'},
            {'name': 'ru_RU-denis-medium'},
            {'name': 'ru_RU-irina-medium'},
            {'name': 'ru_RU-ruslan-medium'},
            
            # Chinese voices
            {'name': 'zh_CN-huayan-medium'},
            {'name': 'zh_CN-huayan-x_low'},
            
            # Arabic voices
            {'name': 'ar_JO-kareem-medium'},
            {'name': 'ar_JO-kareem-low'},
            
            # Hindi voices
            {'name': 'hi_IN-pratham-medium'},
            {'name': 'hi_IN-priyamvada-medium'},
            {'name': 'hi_IN-rohan-medium'},
            
            # Turkish voices
            {'name': 'tr_TR-dfki-medium'},
            {'name': 'tr_TR-fahrettin-medium'},
            {'name': 'tr_TR-fettah-medium'},
            
            # Polish voices
            {'name': 'pl_PL-darkman-medium'},
            {'name': 'pl_PL-gosia-medium'},
            {'name': 'pl_PL-mc_speech-medium'},
            {'name': 'pl_PL-mls_6892-low'},
            
            # Swedish voices
            {'name': 'sv_SE-lisa-medium'},
            {'name': 'sv_SE-nst-medium'},
            
            # Norwegian voices
            {'name': 'no_NO-talesyntese-medium'},
            
            # Danish voices
            {'name': 'da_DK-talesyntese-medium'},
            
            # Finnish voices
            {'name': 'fi_FI-harri-medium'},
            {'name': 'fi_FI-harri-low'},
            
            # Czech voices
            {'name': 'cs_CZ-jirka-medium'},
            {'name': 'cs_CZ-jirka-low'},
            
            # Hungarian voices
            {'name': 'hu_HU-anna-medium'},
            {'name': 'hu_HU-berta-medium'},
            {'name': 'hu_HU-imre-medium'},
            
            # Romanian voices
            {'name': 'ro_RO-mihai-medium'},
            
            # Ukrainian voices
            {'name': 'uk_UA-ukrainian_tts-medium'},
            {'name': 'uk_UA-lada-x_low'},
            
            # Greek voices
            {'name': 'el_GR-rapunzelina-low'},
            
            # Hebrew voices
            {'name': 'he_IL-motek-medium'},
            
            # Vietnamese voices
            {'name': 'vi_VN-vais1000-medium'},
            {'name': 'vi_VN-25hours_single-low'},
            {'name': 'vi_VN-vivos-x_low'},
            
            # Indonesian voices
            {'name': 'id_ID-news_tts-medium'},
            
            # Telugu voices
            {'name': 'te_IN-maya-medium'},
            {'name': 'te_IN-padmavathi-medium'},
            {'name': 'te_IN-venkatesh-medium'},
            
            # Malayalam voices
            {'name': 'ml_IN-arjun-medium'},
            {'name': 'ml_IN-meera-medium'},
            
            # Nepali voices
            {'name': 'ne_NP-chitwan-medium'},
            {'name': 'ne_NP-google-medium'},
            {'name': 'ne_NP-google-x_low'},
            
            # Swahili voices
            {'name': 'sw_CD-lanfrica-medium'},
            
            # Georgian voices
            {'name': 'ka_GE-natia-medium'},
            
            # Kazakh voices
            {'name': 'kk_KZ-iseke-x_low'},
            {'name': 'kk_KZ-issai-high'},
            {'name': 'kk_KZ-raya-x_low'},
            
            # Slovak voices
            {'name': 'sk_SK-lili-medium'},
            
            # Slovenian voices
            {'name': 'sl_SI-artur-medium'},
            
            # Serbian voices
            {'name': 'sr_RS-serbski_institut-medium'},
            
            # Catalan voices
            {'name': 'ca_ES-upc_ona-medium'},
            {'name': 'ca_ES-upc_ona-x_low'},
            {'name': 'ca_ES-upc_pau-x_low'},
            
            # Welsh voices
            {'name': 'cy_GB-bu_tts-medium'},
            {'name': 'cy_GB-gwryw_gogleddol-medium'},
            
            # Icelandic voices
            {'name': 'is_IS-bui-medium'},
            {'name': 'is_IS-salka-medium'},
            {'name': 'is_IS-steinn-medium'},
            {'name': 'is_IS-ugla-medium'},
            
            # Luxembourgish voices
            {'name': 'lb_LU-marylux-medium'},
            
            # Latvian voices
            {'name': 'lv_LV-aivars-medium'},
            
            # Persian voices
            {'name': 'fa_IR-amir-medium'},
            {'name': 'fa_IR-ganji-medium'},
            {'name': 'fa_IR-ganji_adabi-medium'},
            {'name': 'fa_IR-gyro-medium'},
            {'name': 'fa_IR-reza_ibrahim-medium'},
        ]
        
        # Add download URLs for fallback voices
        for voice in fallback_voices:
            voice['download_url'] = f"{self.repo_url}/resolve/main/{voice['name']}.onnx"
            voice['config_url'] = f"{self.repo_url}/resolve/main/{voice['name']}.onnx.json"
        
        logger.info(f"Using fallback list of {len(fallback_voices)} voices")
        return fallback_voices
    
    def get_existing_voices(self) -> set:
        """
        Get set of already downloaded voices.
        
        Returns:
            Set of voice names that are already downloaded
        """
        existing = set()
        
        for file in os.listdir(self.voices_dir):
            if file.endswith('.onnx'):
                voice_name = file.replace('.onnx', '')
                existing.add(voice_name)
        
        logger.info(f"Found {len(existing)} existing voices")
        return existing
    
    def download_voice(self, voice: Dict) -> bool:
        """
        Download a single voice model using piper.download_voices.
        
        Args:
            voice: Voice dictionary with name
            
        Returns:
            True if download successful, False otherwise
        """
        voice_name = voice['name']
        
        try:
            # Check if voice already exists
            model_path = os.path.join(self.voices_dir, f"{voice_name}.onnx")
            config_path = os.path.join(self.voices_dir, f"{voice_name}.onnx.json")
            
            if os.path.exists(model_path) and os.path.exists(config_path):
                logger.info(f"Voice {voice_name} already exists, skipping")
                with self.stats_lock:
                    self.stats['skipped'] += 1
                return True
            
            logger.info(f"Downloading voice: {voice_name}")
            
            # Use piper's built-in download functionality
            import piper.download_voices
            import pathlib
            
            voices_dir_path = pathlib.Path(self.voices_dir)
            piper.download_voices.download_voice(voice_name, voices_dir_path)
            
            # Verify download
            if os.path.exists(model_path) and os.path.exists(config_path):
                model_size = os.path.getsize(model_path) / (1024 * 1024)  # MB
                logger.info(f"Successfully downloaded voice: {voice_name} ({model_size:.1f} MB)")
                with self.stats_lock:
                    self.stats['downloaded'] += 1
                return True
            else:
                logger.error(f"Download verification failed for voice: {voice_name}")
                with self.stats_lock:
                    self.stats['failed'] += 1
                return False
                
        except Exception as e:
            logger.error(f"Failed to download voice {voice_name}: {e}")
            with self.stats_lock:
                self.stats['failed'] += 1
            return False
    
    def download_all_voices(self, max_workers: int = 4) -> Dict:
        """
        Download all available voices in parallel.
        
        Args:
            max_workers: Maximum number of parallel downloads
            
        Returns:
            Dictionary with download statistics
        """
        logger.info("Starting voice download process...")
        
        # Get available voices
        voices = self.get_available_voices()
        
        # Skip existing voices
        existing_voices = self.get_existing_voices()
        voices_to_download = [v for v in voices if v['name'] not in existing_voices]
        
        logger.info(f"Found {len(voices)} total voices")
        logger.info(f"Skipping {len(existing_voices)} existing voices")
        logger.info(f"Downloading {len(voices_to_download)} new voices")
        
        if not voices_to_download:
            logger.info("All voices are already downloaded!")
            return self.stats
        
        # Update stats
        with self.stats_lock:
            self.stats['total'] = len(voices_to_download)
            self.stats['downloaded'] = 0
            self.stats['failed'] = 0
            self.stats['skipped'] = len(existing_voices)
            self.stats['start_time'] = time.time()
        
        # Download voices in parallel
        logger.info(f"Starting parallel download with {max_workers} workers...")
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all download tasks
            future_to_voice = {
                executor.submit(self.download_voice, voice): voice 
                for voice in voices_to_download
            }
            
            # Process completed downloads
            for future in as_completed(future_to_voice):
                voice = future_to_voice[future]
                try:
                    success = future.result()
                    if success:
                        logger.debug(f"Download completed for {voice['name']}")
                    else:
                        logger.warning(f"Download failed for {voice['name']}")
                except Exception as e:
                    logger.error(f"Exception during download of {voice['name']}: {e}")
        
        # Calculate final statistics
        elapsed_time = time.time() - self.stats['start_time']
        
        logger.info("Download completed!")
        logger.info(f"Total voices processed: {self.stats['total']}")
        logger.info(f"Successfully downloaded: {self.stats['downloaded']}")
        logger.info(f"Failed downloads: {self.stats['failed']}")
        logger.info(f"Skipped (already existed): {self.stats['skipped']}")
        logger.info(f"Elapsed time: {elapsed_time:.2f} seconds")
        
        return self.stats.copy()
    
    def list_downloaded_voices(self) -> List[str]:
        """
        List all downloaded voices.
        
        Returns:
            List of downloaded voice names
        """
        voices = []
        
        for file in os.listdir(self.voices_dir):
            if file.endswith('.onnx'):
                voice_name = file.replace('.onnx', '')
                voices.append(voice_name)
        
        voices.sort()
        return voices
    
    def print_voice_summary(self):
        """Print a summary of downloaded voices."""
        voices = self.list_downloaded_voices()
        
        print("\n" + "="*80)
        print("DOWNLOADED VOICES SUMMARY")
        print("="*80)
        
        print(f"Total voices downloaded: {len(voices)}")
        print(f"Voices directory: {self.voices_dir}")
        
        if voices:
            print("\nDownloaded voices:")
            print("-" * 40)
            
            # Group by language
            languages = {}
            for voice in voices:
                if '_' in voice:
                    lang_code = voice.split('_')[0]
                    if lang_code not in languages:
                        languages[lang_code] = []
                    languages[lang_code].append(voice)
            
            for lang_code, lang_voices in sorted(languages.items()):
                print(f"{lang_code.upper()}: {len(lang_voices)} voices")
                for voice in lang_voices[:3]:  # Show first 3 voices
                    print(f"  - {voice}")
                if len(lang_voices) > 3:
                    print(f"  ... and {len(lang_voices) - 3} more")
                print()
        
        print("="*80)


def main():
    """Main function to download all voices."""
    print("Hugging Face ONNX Voice Downloader")
    print("=" * 50)
    
    # Initialize downloader
    downloader = HuggingFaceVoiceDownloader()
    
    # Confirm download
    print(f"\nThis will download all available Piper TTS voices to: {downloader.voices_dir}")
    print("This is a one-time download process.")
    
    response = input("\nProceed with download? (y/N): ")
    if response.lower() != 'y':
        print("Download cancelled")
        return
    
    # Start download
    try:
        stats = downloader.download_all_voices(max_workers=4)
        
        print("\n" + "="*60)
        print("DOWNLOAD COMPLETED")
        print("="*60)
        print(f"Total voices processed: {stats['total']}")
        print(f"Successfully downloaded: {stats['downloaded']}")
        print(f"Failed downloads: {stats['failed']}")
        print(f"Skipped (already existed): {stats['skipped']}")
        print(f"Voices directory: {downloader.voices_dir}")
        
        if stats['failed'] > 0:
            print(f"\nNote: {stats['failed']} voices failed to download.")
            print("Check the log file 'huggingface_voice_download.log' for details.")
        
        # Print summary
        downloader.print_voice_summary()
        
    except KeyboardInterrupt:
        print("\nDownload interrupted by user")
    except Exception as e:
        logger.error(f"Download failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
