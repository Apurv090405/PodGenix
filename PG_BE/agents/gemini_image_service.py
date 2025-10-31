import google.generativeai as genai
import base64
import json
from typing import Optional, Dict, Any
import os
import requests
from PIL import Image, ImageDraw, ImageFont
import io

class GeminiImageService:
    """Service for generating podcast images using Gemini 2.5 Flash for prompts and PIL for image creation"""
    
    def __init__(self, api_key: str = "AIzaSyDfTO_8opteAWZO22bsJrcVIW_io6jQVX4"):
        """Initialize the Gemini image service with API key"""
        self.api_key = api_key
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-2.0-flash-exp')
    
    def generate_podcast_image(self, topic: str, description: str, tone: str = "neutral") -> Optional[str]:
        """
        Generate a podcast poster image based on topic, description, and tone
        
        Args:
            topic: The podcast topic
            description: The podcast description
            tone: The tone of the podcast (neutral, funny, serious, etc.)
            
        Returns:
            Base64 encoded image string or None if generation fails
        """
        try:
            # Use Gemini to generate a detailed image description
            image_description = self._generate_image_description(topic, description, tone)
            
            # Create the image using PIL based on the description
            image_base64 = self._create_image_from_description(image_description, topic, tone)
            
            return image_base64
            
        except Exception as e:
            print(f"Error generating podcast image: {str(e)}")
            # Return a default image as fallback
            return self.create_default_podcast_image()
    
    def _generate_image_description(self, topic: str, description: str, tone: str) -> str:
        """Use Gemini to generate a detailed image description for podcast poster"""
        
        prompt = f"""
Create a modern, high-quality podcast poster in the style of top Spotify podcast covers.

TOPIC: {topic}
DESCRIPTION: {description}
TONE: {tone}

The poster should visually communicate the theme and mood of the podcast. Follow these detailed visual guidelines:

1. Color Scheme and Palette:
Use a color palette that reflects the tone —
- Bold and energetic tones (reds, oranges, deep blues) for exciting or motivational topics.
- Muted or cool tones (greys, navy, teal) for serious or investigative topics.
- Bright pastels (lavender, mint, soft yellow) for lighthearted or casual tones.
Use 2–3 primary colors with 1–2 accent colors.

2. Background Style and Elements:
Use a clean, gradient or abstract background with subtle textures or overlays related to the theme.
Incorporate layered shapes, lines, or icons (e.g., soundwaves, data lines, sports markings, cityscapes, etc.), depending on the subject matter.

3. Typography Style and Placement:
- Title font: Bold, modern sans-serif typeface (e.g., Montserrat, Bebas Neue, or Helvetica Now). Place at the top center or slightly off-center.
- Subtitle or description font: Clean, readable sans-serif (e.g., Lato, Open Sans) in smaller size beneath the title or in a bottom corner.
- Maintain strong hierarchy and alignment. Ensure contrast for readability.

4. Icons or Visual Elements:
Add thematic visuals such as:
- Microphone, waveform, or speaker icons to reinforce the podcast identity.
- Topic-related illustrations or silhouettes (e.g., basketball, books, laptops, city skyline, etc.).
- Optional: include a stylized portrait of the host or a central figure if applicable.

5. Overall Mood and Aesthetic:
Match Spotify-style podcast covers: minimalist, bold, clean, and professional.
Use negative space wisely. Ensure strong contrast and legibility at thumbnail size.

6. Layout and Composition:
Use a balanced visual hierarchy:
- Title (large, bold)
- Visual focus in the center or dynamic corner
- Optional tagline or season info at the bottom
- Composition should be square (1:1 aspect ratio), optimized for digital platforms

Add subtle branding elements (if applicable) like a podcast logo or platform icons.
The poster should be visually striking, emotionally engaging, and represent the podcast clearly and professionally.
"""
        
        try:
            response = self.model.generate_content(prompt)
            return response.text
        except Exception as e:
            print(f"Error generating image description: {str(e)}")
            return self._get_default_description(topic, tone)
    
    def _get_default_description(self, topic: str, tone: str) -> str:
        """Get a default description based on topic and tone"""
        tone_colors = {
            "neutral": "blue and white",
            "funny": "yellow and orange",
            "serious": "dark blue and gray",
            "excited": "red and yellow",
            "calm": "green and blue",
            "dramatic": "black and red",
            "friendly": "green and yellow",
            "angry": "red and black"
        }
        
        colors = tone_colors.get(tone.lower(), "blue and white")
        return f"Professional podcast poster with {colors} color scheme, microphone icon, and clean typography for topic: {topic}"
    
    def _create_image_from_description(self, description: str, topic: str, tone: str) -> str:
        """Create an image using PIL based on the description"""
        try:
            # Create a 400x400 image
            img = Image.new('RGB', (400, 400), color='#1a1a1a')
            draw = ImageDraw.Draw(img)
            
            # Define tone-based colors
            tone_colors = {
                "neutral": ("#4a90e2", "#ffffff"),
                "funny": ("#ffd700", "#ff6b35"),
                "serious": ("#2c3e50", "#bdc3c7"),
                "excited": ("#e74c3c", "#f39c12"),
                "calm": ("#27ae60", "#3498db"),
                "dramatic": ("#000000", "#e74c3c"),
                "friendly": ("#2ecc71", "#f1c40f"),
                "angry": ("#c0392b", "#000000")
            }
            
            primary_color, secondary_color = tone_colors.get(tone.lower(), ("#4a90e2", "#ffffff"))
            
            # Draw background gradient effect
            for i in range(400):
                color_intensity = int(26 + (i / 400) * 50)  # Gradient from dark to lighter
                draw.line([(0, i), (400, i)], fill=(color_intensity, color_intensity, color_intensity))
            
            # Draw microphone icon
            mic_center = (200, 180)
            mic_radius = 60
            
            # Microphone body
            draw.ellipse([mic_center[0] - mic_radius, mic_center[1] - mic_radius, 
                         mic_center[0] + mic_radius, mic_center[1] + mic_radius], 
                        fill=primary_color, outline=secondary_color, width=3)
            
            # Microphone stand
            draw.rectangle([mic_center[0] - 15, mic_center[1] + 40, 
                           mic_center[0] + 15, mic_center[1] + 120], 
                          fill=secondary_color)
            
            # Microphone grill
            for i in range(5):
                y_pos = mic_center[1] - 30 + i * 15
                draw.line([mic_center[0] - 40, y_pos, mic_center[0] + 40, y_pos], 
                         fill=secondary_color, width=2)
            
            # Add topic text
            try:
                # Try to use a better font if available
                font_large = ImageFont.truetype("/System/Library/Fonts/Arial.ttf", 24)
                font_small = ImageFont.truetype("/System/Library/Fonts/Arial.ttf", 16)
            except:
                # Fallback to default font
                font_large = ImageFont.load_default()
                font_small = ImageFont.load_default()
            
            # Draw topic text
            text_bbox = draw.textbbox((0, 0), topic, font=font_large)
            text_width = text_bbox[2] - text_bbox[0]
            text_x = (400 - text_width) // 2
            
            draw.text((text_x, 300), topic, fill=secondary_color, font=font_large)
            
            # Draw "PODCAST" label
            label_bbox = draw.textbbox((0, 0), "PODCAST", font=font_small)
            label_width = label_bbox[2] - label_bbox[0]
            label_x = (400 - label_width) // 2
            
            draw.text((label_x, 330), "PODCAST", fill=primary_color, font=font_small)
            
            # Convert to base64
            buffer = io.BytesIO()
            img.save(buffer, format='PNG')
            img_data = buffer.getvalue()
            
            return base64.b64encode(img_data).decode('utf-8')
            
        except Exception as e:
            print(f"Error creating image from description: {str(e)}")
            return self.create_default_podcast_image()
    
    def generate_image_from_metadata(self, meta_data: Dict[str, Any]) -> Optional[str]:
        """
        Generate podcast image from metadata dictionary
        
        Args:
            meta_data: Dictionary containing podcast metadata
            
        Returns:
            Base64 encoded image string or None if generation fails
        """
        try:
            topic = meta_data.get('topic', 'Podcast')
            description = meta_data.get('description', 'An interesting podcast episode')
            tone = meta_data.get('tone', 'neutral')
            
            return self.generate_podcast_image(topic, description, tone)
            
        except Exception as e:
            print(f"Error generating image from metadata: {str(e)}")
            return None
    
    def create_default_podcast_image(self) -> str:
        """
        Create a default podcast image as fallback
        
        Returns:
            Base64 encoded default image
        """
        try:
            # Create a simple PNG image using PIL
            img = Image.new('RGB', (400, 400), color='#1a1a1a')
            draw = ImageDraw.Draw(img)
            
            # Draw a simple microphone icon
            mic_center = (200, 200)
            mic_radius = 60
            
            # Microphone body
            draw.ellipse([mic_center[0] - mic_radius, mic_center[1] - mic_radius, 
                         mic_center[0] + mic_radius, mic_center[1] + mic_radius], 
                        fill='#4a90e2', outline='#ffffff', width=3)
            
            # Microphone stand
            draw.rectangle([mic_center[0] - 15, mic_center[1] + 40, 
                           mic_center[0] + 15, mic_center[1] + 120], 
                          fill='#ffffff')
            
            # Add "PODCAST" text
            try:
                font = ImageFont.truetype("/System/Library/Fonts/Arial.ttf", 24)
            except:
                font = ImageFont.load_default()
            
            text_bbox = draw.textbbox((0, 0), "PODCAST", font=font)
            text_width = text_bbox[2] - text_bbox[0]
            text_x = (400 - text_width) // 2
            
            draw.text((text_x, 320), "PODCAST", fill='#ffffff', font=font)
            
            # Convert to base64
            buffer = io.BytesIO()
            img.save(buffer, format='PNG')
            img_data = buffer.getvalue()
            
            return base64.b64encode(img_data).decode('utf-8')
            
        except Exception as e:
            print(f"Error creating default image: {str(e)}")
            # Return a minimal base64 PNG as absolute fallback
            return "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="

# Global instance
_gemini_image_service = None

def get_gemini_image_service() -> GeminiImageService:
    """Get the global Gemini image service instance"""
    global _gemini_image_service
    if _gemini_image_service is None:
        _gemini_image_service = GeminiImageService()
    return _gemini_image_service
