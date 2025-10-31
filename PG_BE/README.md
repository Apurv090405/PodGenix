# PodGenix - AI-Powered Podcast Generation

An intelligent podcast generation system that creates complete podcast episodes with segments and scripts using AI.

## Features

- **AI-Powered Content Generation**: Uses Google Gemini AI to generate podcast segments and scripts
- **Direct Audio Generation**: Generate complete podcasts with audio in a single API call
- **News Integration**: Fetches relevant news articles for context and current events
- **Multi-Speaker Support**: Supports 1-3 speakers with natural dialogue generation
- **Voice Selection**: Choose from 11 different voices for each speaker (male and female options)
- **Tone Control**: Select from 8 different tones (neutral, funny, angry, serious, excited, calm, dramatic, friendly)
- **Text-to-Speech**: Generates audio files for each speaker segment using Kokoro TTS
- **Flexible Duration**: Generate podcasts from 1 minute to 2 hours
- **Structured Output**: Generates organized segments with proper word counts
- **RESTful API**: Easy-to-use FastAPI endpoint for integration
- **Base64 Audio Output**: Get audio data directly in API response for immediate playback

## Prerequisites

- Python 3.8+
- Google Gemini API key
- News API key (optional but recommended)

## Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd PodGenix
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**
   
   Create a `.env` file in the root directory:
   ```bash
   # Required: Google Gemini API Key
   GOOGLE_API_KEY=your_google_api_key_here
   
   # Optional: News API Key (for news integration)
   NEWS_API_KEY=your_news_api_key_here
   ```

   **Get your API keys:**
   - **Google Gemini**: [Google AI Studio](https://makersuite.google.com/app/apikey)
   - **News API**: [NewsAPI.org](https://newsapi.org/register)

## Usage

### Running the Server

```bash
python main.py
```

The server will start on `http://localhost:8000`

### API Endpoints

#### Generate Script with Optional Audio (Recommended)
```bash
POST /generate_script
```

**Request Body:**
```json
{
  "topic": "Artificial Intelligence in Healthcare",
  "description": "Exploring how AI is revolutionizing healthcare with machine learning, diagnostics, and patient care innovations.",
  "location": "United States",
  "duration": 30,
  "num_speakers": 2,
  "tone": "professional",
  "generate_audio": true,
  "speaker_voices": ["en_US-lessac-medium", "en_US-vctk-medium"]
}
```

**Response (with audio):**
```json
{
  "podcast_id": "uuid-string",
  "script": "--- Intro: AI Healthcare Overview ---\nSpeaker1: Welcome to today's episode...",
  "segments": [
    {
      "type": "intro",
      "overview": "AI Healthcare Overview",
      "description": "Introduction to AI in healthcare",
      "word_count": 150,
      "script": "Speaker1: Welcome to today's episode...",
      "script_word_count": 148,
      "warning": ""
    }
  ],
  "message": "Script generated successfully with audio.",
  "audio_generated": true,
  "audio_info": {
    "combined_audio_file": "/path/to/podcast.wav",
    "audio_statistics": {
      "total_duration_minutes": 28.5,
      "successful_segments": 12,
      "failed_segments": 0
    },
    "speaker_statistics": {
      "Speaker1": {"total_duration": 15.2, "segments": 6},
      "Speaker2": {"total_duration": 13.3, "segments": 6}
    }
  },
  "audio_base64": "base64-encoded-audio-data"
}
```

#### Generate Podcast (Legacy - generates audio by default)
```bash
POST /generate_podcast
```

**Request Body:**
```json
{
  "topic": "Climate Change Solutions",
  "description": "Exploring innovative solutions to combat climate change through technology and policy.",
  "location": "Global",
  "duration": 20,
  "num_speakers": 2,
  "tone": "serious"
}
```

**Response:** Same as `/generate_script` with `generate_audio: true`

#### Get Available Voices
```bash
GET /available_voices
```

**Response:**
```json
{
  "voices": ["af_heart", "am_adam", "af_alloy", "am_echo", "af_fable", "am_nova", "af_onyx", "am_shimmer"],
  "descriptions": {
    "af_heart": "Female, warm and friendly",
    "am_adam": "Male, deep and authoritative",
    "af_alloy": "Female, clear and professional",
    "am_echo": "Male, smooth and calm",
    "af_fable": "Female, expressive and engaging",
    "am_nova": "Male, energetic and dynamic",
    "af_onyx": "Female, professional and serious",
    "am_shimmer": "Male, friendly and approachable"
  }
}
```

#### Get Available Tones
```bash
GET /available_tones
```

**Response:**
```json
{
  "tones": ["neutral", "funny", "angry", "serious", "excited", "calm", "dramatic", "friendly"],
  "descriptions": {
    "neutral": "Balanced, natural tone",
    "funny": "Light-hearted and humorous",
    "angry": "Intense and emphatic",
    "serious": "Formal and professional",
    "excited": "Energetic and enthusiastic",
    "calm": "Relaxed and soothing",
    "dramatic": "Theatrical and expressive",
    "friendly": "Warm and approachable"
  }
}
```

#### Health Check
```bash
GET /health
```

### Example Usage

#### Generate Script with Audio (Recommended)
```bash
curl -X POST "http://localhost:8000/generate_script" \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "Climate Change Solutions",
    "description": "Exploring innovative solutions to combat climate change through technology and policy.",
    "location": "Global",
    "duration": 20,
    "num_speakers": 2,
    "tone": "serious",
    "generate_audio": true,
    "speaker_voices": ["en_US-lessac-medium", "en_US-vctk-medium"]
  }'
```

#### Generate Script Only
```bash
curl -X POST "http://localhost:8000/generate_script" \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "Space Exploration",
    "description": "Latest developments in space technology and exploration missions.",
    "location": "Houston",
    "duration": 15,
    "num_speakers": 1,
    "tone": "excited",
    "generate_audio": false
  }'
```

#### Use Default Voices
```bash
curl -X POST "http://localhost:8000/generate_script" \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "Future of Work",
    "description": "How remote work and AI are changing the workplace.",
    "location": "Silicon Valley",
    "duration": 25,
    "num_speakers": 3,
    "tone": "professional",
    "generate_audio": true
  }'
```

## Voice and Tone Selection

### Available Voices

The system provides 8 different voices for speaker selection:

- **Female Voices:**
  - `af_heart`: Warm and friendly
  - `af_alloy`: Clear and professional  
  - `af_fable`: Expressive and engaging
  - `af_onyx`: Professional and serious

- **Male Voices:**
  - `am_adam`: Deep and authoritative
  - `am_echo`: Smooth and calm
  - `am_nova`: Energetic and dynamic
  - `am_shimmer`: Friendly and approachable

### Available Tones

Choose from 8 different tones to set the mood of your podcast:

- `neutral`: Balanced, natural tone
- `funny`: Light-hearted and humorous
- `angry`: Intense and emphatic
- `serious`: Formal and professional
- `excited`: Energetic and enthusiastic
- `calm`: Relaxed and soothing
- `dramatic`: Theatrical and expressive
- `friendly`: Warm and approachable

### Testing Voice and Tone Selection

You can test the new voice and tone features using the provided test script:

```bash
python test_voice_tone_selection.py
```

This script will:
- Test the available voices endpoint
- Test the available tones endpoint
- Generate sample podcasts with different voice and tone combinations
- Demonstrate the new functionality

## Architecture

- **`main.py`**: FastAPI server and endpoint definitions
- **`agents/orchestrator.py`**: Main orchestration logic for podcast generation
- **`agents/segment_writer.py`**: AI agent for generating podcast segments
- **`agents/segment_script_writer.py`**: AI agent for generating detailed scripts
- **`agents/tts_service.py`**: Text-to-speech audio generation
- **`agents/speaker_partitioner.py`**: Multi-speaker script partitioning
- **`prompts/segment_prompts.py`**: AI prompt templates
- **`tools/news_fetcher.py`**: News API integration tool
- **`config.py`**: Configuration and environment variable management

## Troubleshooting

### Common Issues

1. **"Google API key not configured"**
   - Ensure `GOOGLE_API_KEY` is set in your `.env` file
   - Verify the API key is valid and has access to Gemini

2. **"News API key not configured"**
   - This is a warning, not an error
   - News fetching will be limited but the system will still work

3. **"Failed to parse segments from AI response"**
   - The AI might be returning malformed JSON
   - Check the logs for the raw response
   - Try adjusting the temperature in the AI configuration

4. **"No valid segments generated"**
   - The AI might be generating invalid content
   - Check the prompt templates in `prompts/segment_prompts.py`
   - Verify the input parameters are reasonable

### Debug Mode

Enable detailed logging by setting the log level in your code:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Development

### Running Tests
```bash
pytest
```

### Code Formatting
```bash
black .
```

### Linting
```bash
flake8
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License.

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review the logs for error details
3. Open an issue on GitHub with detailed information 