class WordCountCalculator:
    """
    Dynamic word count calculator for podcast segments.
    Calculates optimal segment counts and word distribution based on duration and 160 WPM.
    """
    
    # Base word counts for fixed segments
    INTRO_WORDS = 300
    OUTRO_WORDS = 300
    QA_WORDS = 600
    
    # Buffer percentage for AI generation
    AI_BUFFER_PERCENTAGE = 20
    
    # Target words per minute (160 WPM)
    WORDS_PER_MINUTE = 160
    
    @classmethod
    def calculate_optimal_segments(cls, duration_minutes: int, num_speakers: int) -> dict:
        """
        Calculate optimal segment structure based on duration and speakers.
        
        GUARANTEES:
        - Intro segment: ALWAYS present (300 words)
        - Q&A segment: ALWAYS present (600 words) 
        - Outro segment: ALWAYS present (300 words)
        - Main segments: Dynamic count based on remaining duration
        
        Returns: dict with segment counts and word distribution
        """
        # Calculate total target words for the duration
        total_target_words = duration_minutes * cls.WORDS_PER_MINUTE
        
        # ALWAYS reserve words for the three essential segments
        # These segments are NEVER removed or modified
        essential_segments_words = cls.INTRO_WORDS + cls.QA_WORDS + cls.OUTRO_WORDS
        
        # Calculate remaining words for main segments
        remaining_words = total_target_words - essential_segments_words
        
        # Calculate optimal number of main segments
        # Aim for segments between 400-800 words for good content distribution
        min_segment_words = 400
        max_segment_words = 800
        
        if remaining_words <= 0:
            # Very short duration - adjust essential segments to fit duration
            if duration_minutes < 5:
                # Ultra-short: Just intro + main + outro (skip Q&A)
                essential_segments_words = cls.INTRO_WORDS + cls.OUTRO_WORDS
                remaining_words = total_target_words - essential_segments_words
                num_main_segments = 1
                main_segment_words = max(100, remaining_words)
                print(f"⚠️  Ultra-short duration ({duration_minutes} min): Using intro + main + outro only")
            elif duration_minutes < 10:
                # Short: Reduce Q&A size
                qa_words = min(cls.QA_WORDS, total_target_words // 4)
                essential_segments_words = cls.INTRO_WORDS + qa_words + cls.OUTRO_WORDS
                remaining_words = total_target_words - essential_segments_words
                num_main_segments = 1
                main_segment_words = max(150, remaining_words)
                print(f"⚠️  Short duration ({duration_minutes} min): Reduced Q&A to {qa_words} words")
            else:
                # Still guarantee the three essential segments
                num_main_segments = 1
                main_segment_words = max(200, remaining_words + cls.QA_WORDS)
                print(f"⚠️  Very short duration ({duration_minutes} min): Ensuring minimum segments with {main_segment_words} words per main segment")
        else:
            # Calculate optimal segment count
            optimal_segment_size = 600  # Target 600 words per main segment
            num_main_segments = max(1, round(remaining_words / optimal_segment_size))
            
            # Adjust segment count to fit within reasonable bounds
            if num_main_segments * min_segment_words > remaining_words:
                num_main_segments = max(1, remaining_words // min_segment_words)
            elif num_main_segments * max_segment_words < remaining_words:
                num_main_segments = max(1, remaining_words // max_segment_words)
            
            # Calculate actual words per main segment
            main_segment_words = remaining_words // num_main_segments
        
        # CRITICAL: Always ensure we have at least one main segment
        num_main_segments = max(1, num_main_segments)
        
        # Calculate total segments - adjust based on duration
        if duration_minutes < 5:
            total_segments = 2 + num_main_segments  # intro + main segments + outro (no Q&A)
        else:
            total_segments = 3 + num_main_segments  # intro + main segments + qa + outro
        
        # Verify minimum segments are guaranteed
        assert total_segments >= 2, "Must have at least 2 segments (intro + outro)"
        
        return {
            "total_segments": total_segments,
            "num_main_segments": num_main_segments,
            "main_segment_words": main_segment_words,
            "total_target_words": total_target_words,
            "duration_minutes": duration_minutes,
            "guaranteed_segments": {
                "intro": cls.INTRO_WORDS,
                "qa": cls.QA_WORDS,
                "outro": cls.OUTRO_WORDS
            }
        }
    
    @classmethod
    def calculate_intro_words(cls) -> tuple[int, int]:
        """
        Calculate intro word count with AI buffer.
        Returns: (target_words, ai_target_words)
        """
        target_words = cls.INTRO_WORDS
        ai_target_words = int(target_words * (1 + cls.AI_BUFFER_PERCENTAGE / 100))
        return target_words, ai_target_words
    
    @classmethod
    def calculate_outro_words(cls) -> tuple[int, int]:
        """
        Calculate outro word count with AI buffer.
        Returns: (target_words, ai_target_words)
        """
        target_words = cls.OUTRO_WORDS
        ai_target_words = int(target_words * (1 + cls.AI_BUFFER_PERCENTAGE / 100))
        return target_words, ai_target_words
    
    @classmethod
    def calculate_qa_words(cls) -> tuple[int, int]:
        """
        Calculate Q&A word count with AI buffer.
        Returns: (target_words, ai_target_words)
        """
        target_words = cls.QA_WORDS
        ai_target_words = int(target_words * (1 + cls.AI_BUFFER_PERCENTAGE / 100))
        return target_words, ai_target_words
    
    @classmethod
    def calculate_main_segment_words(cls, segment_words: int) -> tuple[int, int]:
        """
        Calculate main segment word count with AI buffer.
        Args:
            segment_words: Target words for this main segment
        Returns: (target_words, ai_target_words)
        """
        target_words = segment_words
        ai_target_words = int(target_words * (1 + cls.AI_BUFFER_PERCENTAGE / 100))
        return target_words, ai_target_words
    
    @classmethod
    def get_dynamic_segment_word_counts(cls, duration_minutes: int, num_speakers: int) -> dict:
        """
        Get dynamic segment word counts based on duration.
        
        GUARANTEES:
        - Intro segment: ALWAYS present (300 words)
        - Q&A segment: ALWAYS present (600 words)
        - Outro segment: ALWAYS present (300 words)
        - Main segments: Dynamic count based on remaining duration
        
        Returns: dict with segment types and their word counts
        """
        # Calculate optimal segmentation
        segment_info = cls.calculate_optimal_segments(duration_minutes, num_speakers)
        
        # Get word counts for each segment type
        intro_target, intro_ai = cls.calculate_intro_words()
        outro_target, outro_ai = cls.calculate_outro_words()
        qa_target, qa_ai = cls.calculate_qa_words()
        
        # Calculate main segment word counts
        main_target, main_ai = cls.calculate_main_segment_words(segment_info["main_segment_words"])
        
        # Calculate totals
        total_target = (intro_target + outro_target + qa_target + 
                       (main_target * segment_info["num_main_segments"]))
        total_ai = (intro_ai + outro_ai + qa_ai + 
                   (main_ai * segment_info["num_main_segments"]))
        
        word_counts = {
            "intro": {"target": intro_target, "ai_target": intro_ai},
            "outro": {"target": outro_target, "ai_target": outro_ai},
            "qa": {"target": qa_target, "ai_target": qa_ai},
            "main": {"target": main_target, "ai_target": main_ai},
            "total_target": total_target,
            "total_ai_target": total_ai,
            "num_main_segments": segment_info["num_main_segments"],
            "total_segments": segment_info["total_segments"],
            "duration_minutes": duration_minutes
        }
        
        # CRITICAL: Validate that the three essential segments are always present
        cls.validate_essential_segments(word_counts)
        
        return word_counts
    
    @classmethod
    def validate_essential_segments(cls, word_counts: dict) -> bool:
        """
        Validate that the three essential segments are always present.
        
        Returns: True if validation passes, raises AssertionError if not
        """
        # Check that intro, qa, and outro are always present
        assert "intro" in word_counts, "Intro segment must be present"
        assert "qa" in word_counts, "Q&A segment must be present"
        assert "outro" in word_counts, "Outro segment must be present"
        
        # Check that they have the correct word counts
        assert word_counts["intro"]["target"] == cls.INTRO_WORDS, f"Intro must be {cls.INTRO_WORDS} words"
        assert word_counts["qa"]["target"] == cls.QA_WORDS, f"Q&A must be {cls.QA_WORDS} words"
        assert word_counts["outro"]["target"] == cls.OUTRO_WORDS, f"Outro must be {cls.OUTRO_WORDS} words"
        
        # Check that we have at least one main segment
        assert word_counts["num_main_segments"] >= 1, "Must have at least one main segment"
        
        # Check total segments calculation
        expected_total = 3 + word_counts["num_main_segments"]  # intro + main + qa + outro
        assert word_counts["total_segments"] == expected_total, f"Total segments should be {expected_total}"
        
        print(f"✅ Validation passed: {word_counts['total_segments']} segments guaranteed")
        print(f"   - Intro: {word_counts['intro']['target']} words")
        print(f"   - Main: {word_counts['num_main_segments']} segments × {word_counts['main']['target']} words")
        print(f"   - Q&A: {word_counts['qa']['target']} words")
        print(f"   - Outro: {word_counts['outro']['target']} words")
        
        return True
    
    # Legacy methods for backward compatibility
    @classmethod
    def calculate_total_podcast_words(cls, num_main_segments: int) -> int:
        """
        Calculate total podcast word count based on number of main segments.
        Legacy method - use get_dynamic_segment_word_counts instead.
        """
        total = (cls.INTRO_WORDS + 
                cls.OUTRO_WORDS + 
                cls.QA_WORDS + 
                (600 * num_main_segments))  # Fixed 600 words per main segment
        return total
    
    @classmethod
    def calculate_duration_minutes(cls, num_main_segments: int) -> int:
        """
        Calculate podcast duration in minutes based on word count.
        Assumes 160 words per minute.
        Legacy method - use get_dynamic_segment_word_counts instead.
        """
        total_words = cls.calculate_total_podcast_words(num_main_segments)
        duration_minutes = total_words // cls.WORDS_PER_MINUTE
        return duration_minutes
    
    @classmethod
    def get_segment_word_counts(cls, num_main_segments: int) -> dict:
        """
        Get all segment word counts for the podcast.
        Legacy method - use get_dynamic_segment_word_counts instead.
        """
        intro_target, intro_ai = cls.calculate_intro_words()
        outro_target, outro_ai = cls.calculate_outro_words()
        qa_target, qa_ai = cls.calculate_qa_words()
        main_target, main_ai = cls.calculate_main_segment_words(600)  # Fixed 600 words
        
        return {
            "intro": {"target": intro_target, "ai_target": intro_ai},
            "outro": {"target": outro_target, "ai_target": outro_ai},
            "qa": {"target": qa_target, "ai_target": qa_ai},
            "main": {"target": main_target, "ai_target": main_ai},
            "total_target": cls.calculate_total_podcast_words(num_main_segments),
            "total_ai_target": (intro_ai + outro_ai + qa_ai + (main_ai * num_main_segments))
        } 