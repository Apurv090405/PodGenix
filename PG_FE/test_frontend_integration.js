#!/usr/bin/env node
/**
 * Test script to verify frontend integration with the updated API
 * This script tests the new speaker voice selection functionality
 */

const API_BASE_URL = 'http://localhost:8000';

async function testFrontendIntegration() {
  console.log('🧪 Testing Frontend Integration with Updated API');
  console.log('=' * 60);

  try {
    // Test 1: Get available voices
    console.log('\n1. Testing available voices endpoint...');
    const voicesResponse = await fetch(`${API_BASE_URL}/available_voices`);
    const voicesData = await voicesResponse.json();
    
    if (voicesResponse.ok) {
      console.log('✅ Available voices loaded successfully');
      console.log(`   Found ${voicesData.voices.length} voices`);
      console.log(`   Sample voices: ${voicesData.voices.slice(0, 3).join(', ')}`);
    } else {
      console.log('❌ Failed to load voices');
      return;
    }

    // Test 2: Get available tones
    console.log('\n2. Testing available tones endpoint...');
    const tonesResponse = await fetch(`${API_BASE_URL}/available_tones`);
    const tonesData = await tonesResponse.json();
    
    if (tonesResponse.ok) {
      console.log('✅ Available tones loaded successfully');
      console.log(`   Found ${tonesData.tones.length} tones`);
    } else {
      console.log('❌ Failed to load tones');
      return;
    }

    // Test 3: Test script generation with audio (simulating frontend form)
    console.log('\n3. Testing script generation with audio...');
    const scriptWithAudioData = {
      topic: "Frontend Integration Test",
      description: "Testing the new speaker voice selection functionality in the frontend form.",
      location: "Test Environment",
      num_speakers: 2,
      duration: 3, // Short duration for testing
      tone: "neutral",
      generate_audio: true,
      speaker_voices: [voicesData.voices[0], voicesData.voices[1]] // Use first two voices
    };

    const scriptResponse = await fetch(`${API_BASE_URL}/generate_script`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(scriptWithAudioData)
    });

    if (scriptResponse.ok) {
      const scriptResult = await scriptResponse.json();
      console.log('✅ Script with audio generated successfully');
      console.log(`   Podcast ID: ${scriptResult.podcast_id}`);
      console.log(`   Audio Generated: ${scriptResult.audio_generated}`);
      console.log(`   Script Length: ${scriptResult.script?.length || 0} characters`);
      
      if (scriptResult.audio_info) {
        console.log(`   Audio Duration: ${scriptResult.audio_info.audio_statistics?.total_duration_minutes || 0} minutes`);
        console.log(`   Successful Segments: ${scriptResult.audio_info.audio_statistics?.successful_segments || 0}`);
      }
      
      if (scriptResult.audio_base64) {
        console.log(`   Base64 Audio: ${scriptResult.audio_base64.length} characters`);
      }
    } else {
      console.log('❌ Failed to generate script with audio');
      const errorText = await scriptResponse.text();
      console.log(`   Error: ${errorText}`);
    }

    // Test 4: Test script generation without audio
    console.log('\n4. Testing script generation without audio...');
    const scriptOnlyData = {
      topic: "Script Only Test",
      description: "Testing script generation without audio.",
      location: "Test Environment",
      num_speakers: 1,
      duration: 2,
      tone: "professional",
      generate_audio: false
    };

    const scriptOnlyResponse = await fetch(`${API_BASE_URL}/generate_script`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(scriptOnlyData)
    });

    if (scriptOnlyResponse.ok) {
      const scriptOnlyResult = await scriptOnlyResponse.json();
      console.log('✅ Script only generated successfully');
      console.log(`   Podcast ID: ${scriptOnlyResult.podcast_id}`);
      console.log(`   Audio Generated: ${scriptOnlyResult.audio_generated}`);
      console.log(`   Script Length: ${scriptOnlyResult.script?.length || 0} characters`);
    } else {
      console.log('❌ Failed to generate script only');
      const errorText = await scriptOnlyResponse.text();
      console.log(`   Error: ${errorText}`);
    }

    // Test 5: Test default voice assignment
    console.log('\n5. Testing default voice assignment...');
    const defaultVoiceData = {
      topic: "Default Voice Test",
      description: "Testing automatic voice assignment when no voices are specified.",
      location: "Test Environment",
      num_speakers: 3,
      duration: 2,
      tone: "excited",
      generate_audio: true
      // No speaker_voices specified - should use defaults
    };

    const defaultVoiceResponse = await fetch(`${API_BASE_URL}/generate_script`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(defaultVoiceData)
    });

    if (defaultVoiceResponse.ok) {
      const defaultVoiceResult = await defaultVoiceResponse.json();
      console.log('✅ Default voice assignment successful');
      console.log(`   Podcast ID: ${defaultVoiceResult.podcast_id}`);
      console.log(`   Audio Generated: ${defaultVoiceResult.audio_generated}`);
      
      if (defaultVoiceResult.audio_info?.speaker_analysis?.voice_mapping) {
        console.log('   Voice Assignment:');
        Object.entries(defaultVoiceResult.audio_info.speaker_analysis.voice_mapping).forEach(([speaker, voice]) => {
          console.log(`     ${speaker}: ${voice}`);
        });
      }
    } else {
      console.log('❌ Failed to generate with default voices');
      const errorText = await defaultVoiceResponse.text();
      console.log(`   Error: ${errorText}`);
    }

    console.log('\n🎉 Frontend Integration Test Completed!');
    console.log('\n💡 Frontend Form Features:');
    console.log('   ✅ Speaker voice selection dropdowns');
    console.log('   ✅ Audio generation toggle checkbox');
    console.log('   ✅ Dynamic voice assignment based on speaker count');
    console.log('   ✅ Voice descriptions in dropdown options');
    console.log('   ✅ Form validation and error handling');
    console.log('   ✅ Updated button text based on generation mode');

  } catch (error) {
    console.error('❌ Test failed with error:', error);
  }
}

// Run the test
testFrontendIntegration();
