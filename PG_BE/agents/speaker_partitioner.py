import re
from typing import List, Dict, Tuple
from dataclasses import dataclass

@dataclass
class SpeakerSegment:
    """Represents a segment of text spoken by a specific speaker"""
    speaker: str
    text: str
    segment_index: int
    speaker_index: int

class SpeakerPartitioner:
    """
    Partitions podcast scripts into speaker segments for multi-speaker podcasts.
    Handles Speaker1:, Speaker2:, Speaker3: format and creates structured segments.
    """
    
    def __init__(self):
        # Regex pattern to match speaker labels
        self.speaker_pattern = re.compile(r'^(Speaker\d+):\s*(.*)$', re.MULTILINE)
    
    def validate_speaker_format(self, script: str, expected_speakers: int = None) -> Tuple[bool, List[str]]:
        """
        Validate that the script follows the correct speaker format.
        
        Args:
            script: The script text to validate
            expected_speakers: Expected number of speakers (optional)
            
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        if not script or not script.strip():
            errors.append("Script is empty")
            return False, errors
        
        lines = script.strip().split('\n')
        speaker_lines = []
        
        for i, line in enumerate(lines, 1):
            line = line.strip()
            if not line:
                continue
                
            # Check if line starts with Speaker format
            if line.startswith('Speaker') and ':' in line:
                speaker_lines.append(line)
            else:
                # Check if this might be a speaker line without proper format
                if any(keyword in line.lower() for keyword in ['host:', 'guest:', 'sarah:', 'dr.', 'john']):
                    errors.append(f"Line {i}: Found non-standard speaker format: '{line[:50]}...' - Use 'Speaker1:', 'Speaker2:', etc.")
        
        # Check for proper speaker numbering
        speakers_found = set()
        for line in speaker_lines:
            match = self.speaker_pattern.match(line)
            if match:
                speaker_num = match.group(1)
                speakers_found.add(speaker_num)
        
        if not speakers_found:
            errors.append("No valid speaker labels found (Speaker1:, Speaker2:, etc.)")
            return False, errors
        
        # Check if Speaker1 exists (should be the host)
        if 'Speaker1' not in speakers_found:
            errors.append("Speaker1 (host) not found - Speaker1: should be the first speaker")
        
        # Check speaker count if expected_speakers is provided
        if expected_speakers is not None:
            actual_speakers = len(speakers_found)
            if actual_speakers != expected_speakers:
                errors.append(f"Expected {expected_speakers} speakers but found {actual_speakers}: {sorted(speakers_found)}")
        
        return len(errors) == 0, errors
    
    def partition_script(self, script: str, segment_index: int, expected_speakers: int = None) -> List[SpeakerSegment]:
        """
        Partition a script into speaker segments.
        
        Args:
            script: The full script text with speaker labels
            segment_index: Index of the segment in the podcast
            expected_speakers: Expected number of speakers (optional)
            
        Returns:
            List of SpeakerSegment objects
        """
        if not script or not script.strip():
            return []
        
        # Clean the script first to remove any problematic characters
        script = self.clean_script_for_tts(script)
        
        # Validate speaker format first
        is_valid, errors = self.validate_speaker_format(script, expected_speakers)
        if not is_valid:
            print(f"⚠️  Speaker format validation failed for segment {segment_index}:")
            for error in errors:
                print(f"   - {error}")
            print("   Attempting to partition anyway...")
        
        # Split by speaker labels
        segments = []
        lines = script.strip().split('\n')
        current_speaker = None
        current_text = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Check if this line starts with a speaker label
            match = self.speaker_pattern.match(line)
            if match:
                # Save previous speaker's text if exists
                if current_speaker and current_text:
                    text_content = ' '.join(current_text).strip()
                    if text_content:  # Only add if there's actual content
                        segments.append(SpeakerSegment(
                            speaker=current_speaker,
                            text=text_content,
                            segment_index=segment_index,
                            speaker_index=len(segments)
                        ))
                
                # Start new speaker
                current_speaker = match.group(1)
                current_text = [match.group(2)] if match.group(2).strip() else []
            else:
                # Continue current speaker's text
                if current_speaker:
                    current_text.append(line)
        
        # Don't forget the last speaker
        if current_speaker and current_text:
            text_content = ' '.join(current_text).strip()
            if text_content:  # Only add if there's actual content
                segments.append(SpeakerSegment(
                    speaker=current_speaker,
                    text=text_content,
                    segment_index=segment_index,
                    speaker_index=len(segments)
                ))
        
        return segments
    
    def clean_script_for_tts(self, script: str) -> str:
        """
        Clean script text to prevent TTS/phonemizer issues.
        
        Args:
            script: Raw script text
            
        Returns:
            Cleaned script text
        """
        if not script:
            return ""
        
        # Remove only control characters (keep Unicode for non-English languages)
        # \x00-\x1F are control characters, \x7F-\x9F are extended control characters
        import re
        script = re.sub(r'[\x00-\x1F\x7F-\x9F]', '', script)
        
        # Remove any empty speaker lines
        lines = script.split('\n')
        cleaned_lines = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Check if it's a speaker line with no content
            if line.startswith('Speaker') and ':' in line:
                speaker_part, content = line.split(':', 1)
                if not content.strip():
                    continue  # Skip empty speaker lines
            
            cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines)
    
    def partition_podcast_segments(self, podcast_segments: List[Dict], expected_speakers: int = None) -> List[Dict]:
        """
        Partition all podcast segments into speaker segments.
        
        Args:
            podcast_segments: List of podcast segments with scripts
            expected_speakers: Expected number of speakers (optional)
            
        Returns:
            List of segments with speaker partitions added
        """
        partitioned_segments = []
        
        for segment in podcast_segments:
            # Create a copy of the segment
            partitioned_segment = segment.copy()
            
            # Get the script
            script = segment.get('script', '')
            
            # Partition the script by speakers
            speaker_segments = self.partition_script(script, len(partitioned_segments), expected_speakers)
            
            # Add speaker segments to the segment
            partitioned_segment['speaker_segments'] = [
                {
                    'speaker': seg.speaker,
                    'text': seg.text,
                    'segment_index': seg.segment_index,
                    'speaker_index': seg.speaker_index
                }
                for seg in speaker_segments
            ]
            
            # Add speaker summary
            partitioned_segment['speakers_in_segment'] = list(set(seg.speaker for seg in speaker_segments))
            partitioned_segment['total_speaker_segments'] = len(speaker_segments)
            
            partitioned_segments.append(partitioned_segment)
        
        return partitioned_segments
    
    def get_speaker_statistics(self, partitioned_segments: List[Dict]) -> Dict:
        """
        Get statistics about speaker distribution across all segments.
        
        Args:
            partitioned_segments: List of partitioned segments
            
        Returns:
            Dictionary with speaker statistics
        """
        all_speakers = set()
        speaker_word_counts = {}
        speaker_segment_counts = {}
        
        for segment in partitioned_segments:
            speaker_segments = segment.get('speaker_segments', [])
            for speaker_seg in speaker_segments:
                speaker = speaker_seg['speaker']
                text = speaker_seg['text']
                
                all_speakers.add(speaker)
                
                # Count words
                word_count = len(text.split())
                speaker_word_counts[speaker] = speaker_word_counts.get(speaker, 0) + word_count
                
                # Count segments
                speaker_segment_counts[speaker] = speaker_segment_counts.get(speaker, 0) + 1
        
        return {
            'total_speakers': len(all_speakers),
            'speakers': sorted(list(all_speakers)),
            'speaker_word_counts': speaker_word_counts,
            'speaker_segment_counts': speaker_segment_counts,
            'total_segments': len(partitioned_segments)
        }
    
    def format_speaker_segments_for_display(self, partitioned_segments: List[Dict]) -> str:
        """
        Format speaker segments for display in a readable format.
        
        Args:
            partitioned_segments: List of partitioned segments
            
        Returns:
            Formatted string showing all speaker segments
        """
        formatted_output = []
        
        for segment_idx, segment in enumerate(partitioned_segments):
            segment_type = segment.get('type', 'unknown')
            overview = segment.get('overview', 'No overview')
            
            formatted_output.append(f"\n=== Segment {segment_idx + 1}: {segment_type.title()} - {overview} ===")
            
            speaker_segments = segment.get('speaker_segments', [])
            for speaker_seg in speaker_segments:
                speaker = speaker_seg['speaker']
                text = speaker_seg['text']
                formatted_output.append(f"\n{speaker}: {text}")
        
        return '\n'.join(formatted_output)
