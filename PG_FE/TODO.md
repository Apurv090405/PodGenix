# Playback State Synchronization Implementation

## Overview
Implement global playback state management using React Context API to synchronize playback between PodcastCard and Player components. The context will handle all playback states including audio loading, buffering, play/pause, current track info, and progress.

## Tasks

### 1. Create PlaybackContext
- Create `PodGenix-FE/src/react-app/context/PlaybackContext.tsx`
- Define context interface with state and control functions
- Include states: isPlaying, currentPodcast, currentTime, duration, volume, isMuted, isLoading, isBuffering, audioSrc
- Include controls: play, pause, setCurrentTime, setVolume, toggleMute, loadAudio

### 2. Wrap App with PlaybackContext Provider
- Modify `PodGenix-FE/src/react-app/App.tsx`
- Wrap the entire app with PlaybackContext provider at root level

### 3. Refactor PodcastCard Component
- Modify `PodGenix-FE/src/react-app/components/PodcastCard.tsx`
- Use PlaybackContext to trigger play when play button is clicked
- Pass podcast data to context for playback

### 4. Refactor Player Component
- Modify `PodGenix-FE/src/react-app/components/Player.tsx`
- Consume PlaybackContext for all playback state and controls
- Update UI to reflect current playback state immediately
- Handle audio element controls via context

### 5. Test and Fix Issues
- Test playback functionality and UI synchronization
- Fix any CSS or UI issues related to playback
- Ensure immediate UI updates when podcast is selected

## Dependencies
- React Context API
- Existing Tailwind CSS styling
- Audio playback functionality in PodcastCard

## Notes
- Playback context provider wraps entire app at root level
- Context handles all audio states including loading and buffering
- UI updates immediately when podcast is selected to play
