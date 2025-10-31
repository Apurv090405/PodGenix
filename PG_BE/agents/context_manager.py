import json
from typing import List, Dict, Any
from agents.word_count_calculator import WordCountCalculator

class PodcastContextManager:
    """
    Manages context between podcast segments to maintain continuity and references.
    Stores summaries and key points from each segment for context-aware generation.
    """
    
    def __init__(self):
        self.segment_summaries = []
        self.key_points = []
        self.previous_topics = []
        self.segment_order = []
    
    def add_segment_summary(self, segment_type: str, overview: str, description: str, 
                           key_points: List[str], word_count: int) -> None:
        """
        Add a summary of a completed segment for context.
        """
        # Validate inputs and provide defaults if needed
        if not overview:
            overview = "No overview available"
        if not description:
            description = "No description available"
        if not key_points:
            key_points = [f"Covered {overview}"]
        if not word_count:
            word_count = 0
            
        summary = {
            "type": segment_type,
            "overview": overview,
            "description": description,
            "key_points": key_points,
            "word_count": word_count,
            "order": len(self.segment_summaries) + 1
        }
        self.segment_summaries.append(summary)
        self.key_points.extend(key_points)
        self.previous_topics.append(overview)
        self.segment_order.append(segment_type)
    
    def get_context_for_segment(self, segment_type: str, segment_index: int) -> Dict[str, Any]:
        """
        Get relevant context for a specific segment to maintain continuity.
        """
        if segment_index == 0:
            # First segment (intro) - no previous context needed
            return {
                "previous_segments": [],
                "key_points": [],
                "context_instructions": "This is the introduction segment. Set up the topic and preview what's coming.",
                "references": []
            }
        
        # Get context from previous segments
        previous_segments = self.segment_summaries[:segment_index]
        relevant_key_points = self.key_points[:segment_index * 3]  # Last 3 key points per segment
        
        # Generate context instructions based on segment type
        if segment_type == "main":
            context_instructions = self._get_main_segment_context(previous_segments, segment_index)
        elif segment_type == "qa":
            context_instructions = self._get_qa_context(previous_segments)
        elif segment_type == "outro":
            context_instructions = self._get_outro_context(previous_segments)
        else:
            context_instructions = "Continue naturally from previous segments."
        
        # Create references for natural conversation flow
        references = self._create_natural_references(previous_segments, segment_type)
        
        return {
            "previous_segments": previous_segments,
            "key_points": relevant_key_points,
            "context_instructions": context_instructions,
            "references": references
        }
    
    def _get_main_segment_context(self, previous_segments: List[Dict], segment_index: int) -> str:
        """Generate context instructions for main segments."""
        if segment_index == 1:
            return "This is the first main segment. Reference the introduction naturally and build on the topic overview."
        else:
            return f"This is main segment {segment_index}. Reference previous segments naturally using phrases like 'building on what we discussed', 'as we explored earlier', or 'continuing our conversation about'."
    
    def _get_qa_context(self, previous_segments: List[Dict]) -> str:
        """Generate context instructions for Q&A segment."""
        return "This is the Q&A segment. Reference key points from previous segments naturally. Ask questions that build on what was discussed and provide answers that connect to earlier content."
    
    def _get_outro_context(self, previous_segments: List[Dict]) -> str:
        """Generate context instructions for outro segment."""
        return "This is the outro segment. Summarize key points from all previous segments naturally. Use phrases like 'as we've explored today', 'throughout our discussion', and 'from our conversation' to tie everything together."
    
    def _create_natural_references(self, previous_segments: List[Dict], current_type: str) -> List[str]:
        """Create natural reference phrases for conversational flow."""
        references = []
        
        if not previous_segments:
            return references
        
        # Add natural transition phrases
        if current_type == "main":
            references.extend([
                "As we discussed in the introduction...",
                "Building on what we've established...",
                "Continuing our exploration of...",
                "Following up on our earlier discussion..."
            ])
        elif current_type == "qa":
            references.extend([
                "Based on what we've covered...",
                "Drawing from our earlier discussion...",
                "As we explored in previous segments...",
                "Building on the key points we discussed..."
            ])
        elif current_type == "outro":
            references.extend([
                "Throughout our conversation today...",
                "As we've explored together...",
                "From our comprehensive discussion...",
                "Building on all we've covered..."
            ])
        
        return references
    
    def get_full_context_summary(self) -> str:
        """Get a complete context summary for the entire podcast."""
        if not self.segment_summaries:
            return "No segments completed yet."
        
        summary_parts = []
        for summary in self.segment_summaries:
            summary_parts.append(
                f"{summary['order']}. {summary['type'].title()}: {summary['overview']} - {summary['description']}"
            )
        
        return "\n".join(summary_parts)
    
    def clear_context(self) -> None:
        """Clear all context for a new podcast generation."""
        self.segment_summaries.clear()
        self.key_points.clear()
        self.previous_topics.clear()
        self.segment_order.clear() 