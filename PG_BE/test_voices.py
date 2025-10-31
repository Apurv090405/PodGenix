#!/usr/bin/env python3
"""
Test script to verify voice download and usage.

This script will:
1. Check if voices are downloaded
2. Test the Piper TTS service with downloaded voices
3. Generate a sample audio file
"""

import os
import sys
import logging
from pathlib import Path

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_voice_download():
    """Test if voices are downloaded correctly."""
    print("Testing voice download...")
    
    voices_dir = "voices"
    if not os.path.exists(voices_dir):
        print(f"❌ Voices directory '{voices_dir}' not found")
        return False
    
    voice_files = [f for f in os.listdir(voices_dir) if f.endswith('.onnx')]
    config_files = [f for f in os.listdir(voices_dir) if f.endswith('.onnx.json')]
    
    print(f"✅ Found {len(voice_files)} voice models")
    print(f"✅ Found {len(config_files)} config files")
    
    if len(voice_files) == 0:
        print("❌ No voice models found")
        return False
    
    # Check if each voice has a corresponding config file
    missing_configs = []
    for voice_file in voice_files:
        config_file = voice_file + '.json'
        if config_file not in config_files:
            missing_configs.append(voice_file)
    
    if missing_configs:
        print(f"⚠️  {len(missing_configs)} voices missing config files:")
        for voice in missing_configs[:3]:
            print(f"   - {voice}")
        if len(missing_configs) > 3:
            print(f"   ... and {len(missing_configs) - 3} more")
    else:
        print("✅ All voices have corresponding config files")
    
    return True

def test_piper_service():
    """Test the Piper TTS service with downloaded voices."""
    print("\nTesting Piper TTS service...")
    
    try:
        from agents.piper_tts_service import PiperTTSService
        
        # Initialize the service
        tts_service = PiperTTSService(output_dir="test_audio_output")
        
        # Get available voices
        available_voices = tts_service.get_available_voices()
        print(f"✅ Piper TTS service initialized with {len(available_voices)} voices")
        
        if len(available_voices) == 0:
            print("❌ No voices available in Piper TTS service")
            return False
        
        # Show first few voices
        print("Sample available voices:")
        for voice in available_voices[:5]:
            print(f"   - {voice}")
        if len(available_voices) > 5:
            print(f"   ... and {len(available_voices) - 5} more")
        
        return True
        
    except ImportError as e:
        print(f"❌ Failed to import Piper TTS service: {e}")
        return False
    except Exception as e:
        print(f"❌ Error testing Piper TTS service: {e}")
        return False

def test_audio_generation():
    """Test audio generation with a sample text."""
    print("\nTesting audio generation...")
    
    try:
        from agents.piper_tts_service import PiperTTSService
        from agents.speaker_partitioner import SpeakerSegment
        
        # Initialize the service
        tts_service = PiperTTSService(output_dir="test_audio_output")
        
        # Create a test speaker segment
        test_segment = SpeakerSegment(
            speaker="Speaker1",
            text="Hello, this is a test of the Piper TTS service with downloaded voices.",
            segment_index=0,
            speaker_index=0
        )
        
        # Generate audio
        audio_segment = tts_service.generate_audio_for_segment(test_segment)
        
        print(f"✅ Audio generated successfully: {audio_segment.audio_file}")
        print(f"   Duration: {audio_segment.duration:.2f} seconds")
        print(f"   Speaker: {audio_segment.speaker}")
        
        # Check if file exists
        if os.path.exists(audio_segment.audio_file):
            file_size = os.path.getsize(audio_segment.audio_file) / 1024  # KB
            print(f"   File size: {file_size:.1f} KB")
            return True
        else:
            print("❌ Audio file was not created")
            return False
            
    except Exception as e:
        print(f"❌ Error testing audio generation: {e}")
        return False

def main():
    """Main test function."""
    print("Piper TTS Voice Download Test")
    print("=" * 40)
    
    # Test voice download
    download_ok = test_voice_download()
    
    # Test Piper service
    service_ok = test_piper_service()
    
    # Test audio generation
    audio_ok = test_audio_generation()
    
    # Summary
    print("\n" + "=" * 40)
    print("TEST SUMMARY")
    print("=" * 40)
    
    if download_ok:
        print("✅ Voice download: PASSED")
    else:
        print("❌ Voice download: FAILED")
    
    if service_ok:
        print("✅ Piper TTS service: PASSED")
    else:
        print("❌ Piper TTS service: FAILED")
    
    if audio_ok:
        print("✅ Audio generation: PASSED")
    else:
        print("❌ Audio generation: FAILED")
    
    if download_ok and service_ok and audio_ok:
        print("\n🎉 All tests passed! Voices are working correctly.")
    else:
        print("\n⚠️  Some tests failed. Check the errors above.")
    
    # Cleanup test files
    test_dir = "test_audio_output"
    if os.path.exists(test_dir):
        import shutil
        shutil.rmtree(test_dir)
        print(f"\n🧹 Cleaned up test directory: {test_dir}")

if __name__ == "__main__":
    main()
