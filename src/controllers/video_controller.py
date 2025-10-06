"""
Video Controller System
Handles video playback using pyvidplayer2
"""

import os
import glob
import time
import threading

# Video player imports
VIDEO_AVAILABLE = False
pygame = None
pyvidplayer2 = None

try:
    import pygame  # type: ignore
    import pyvidplayer2  # type: ignore
    VIDEO_AVAILABLE = True
except ImportError as e:
    print(f"⚠️  Video functionality not available: {e}")
    print("Install with: pip install pygame pyvidplayer2")


class VideoController:
    def __init__(self, video_folder="videos"):
        self.video_folder = video_folder
        self.video_player = None
        self.current_video = None
        self.video_files = []
        self.current_video_index = 0
        self.video_state = "stopped"  # stopped, playing, paused
        self.video_available = VIDEO_AVAILABLE
        
        if self.video_available:
            self._initialize_video_system()
        else:
            print("🎥 Video system disabled - missing dependencies")
    
    def _initialize_video_system(self):
        """Initialize pygame and scan for video files"""
        try:
            pygame.mixer.pre_init(frequency=22050, size=-16, channels=2, buffer=512)
            pygame.mixer.init()
            print("🎵 Pygame audio initialized")
            
            self._scan_video_files()
            print(f"🎥 Video system initialized - found {len(self.video_files)} video files")
        except Exception as e:
            print(f"❌ Failed to initialize video system: {e}")
            self.video_available = False
    
    def _scan_video_files(self):
        """Scan video folder for supported video files"""
        if not os.path.exists(self.video_folder):
            os.makedirs(self.video_folder)
            print(f"📁 Created video folder: {self.video_folder}")
        
        # Supported video extensions
        extensions = ['*.mp4', '*.avi', '*.mov', '*.mkv', '*.wmv', '*.flv', '*.webm']
        self.video_files = []
        
        for ext in extensions:
            pattern = os.path.join(self.video_folder, ext)
            self.video_files.extend(glob.glob(pattern))
        
        self.video_files.sort()  # Sort alphabetically
        
        if self.video_files:
            print(f"📹 Found video files: {[os.path.basename(f) for f in self.video_files]}")
        else:
            print(f"📂 No video files found in {self.video_folder}")
    
    def get_status(self):
        """Get current video status"""
        return {
            'available': self.video_available,
            'state': self.video_state,
            'current_video': os.path.basename(self.current_video) if self.current_video else None,
            'video_count': len(self.video_files),
            'current_index': self.current_video_index,
            'video_files': [os.path.basename(f) for f in self.video_files]
        }
    
    def load_video(self, video_path=None, video_index=None):
        """Load a video file"""
        if not self.video_available:
            print("❌ Video system not available")
            return False
        
        try:
            # Determine which video to load
            if video_index is not None:
                if 0 <= video_index < len(self.video_files):
                    video_path = self.video_files[video_index]
                    self.current_video_index = video_index
                else:
                    print(f"❌ Invalid video index: {video_index}")
                    return False
            elif video_path is None:
                # Load first available video
                if self.video_files:
                    video_path = self.video_files[0]
                    self.current_video_index = 0
                else:
                    print("❌ No video files available")
                    return False
            
            # Clean up existing player
            if self.video_player:
                self.video_player.close()
            
            # Create new video player
            self.video_player = pyvidplayer2.Video(video_path)
            self.current_video = video_path
            self.video_state = "stopped"
            
            print(f"🎬 Loaded video: {os.path.basename(video_path)}")
            return True
            
        except Exception as e:
            print(f"❌ Failed to load video: {e}")
            return False
    
    def play_video(self):
        """Play the current video"""
        if not self.video_available or not self.video_player:
            print("❌ No video loaded")
            return False
        
        try:
            if self.video_state == "paused":
                self.video_player.resume()
                print("▶️  Video resumed")
            else:
                self.video_player.play()
                print(f"▶️   Playing: {os.path.basename(self.current_video)}")
            
            self.video_state = "playing"
            return True
            
        except Exception as e:
            print(f"❌ Failed to play video: {e}")
            return False
    
    def pause_video(self):
        """Pause the current video"""
        if not self.video_available or not self.video_player:
            return False
        
        try:
            self.video_player.pause()
            self.video_state = "paused"
            print("⏸️   Video paused")
            return True
        except Exception as e:
            print(f"❌ Failed to pause video: {e}")
            return False
    
    def stop_video(self):
        """Stop the current video"""
        if not self.video_available or not self.video_player:
            return False
        
        try:
            self.video_player.stop()
            self.video_state = "stopped"
            print("⏹️   Video stopped")
            return True
        except Exception as e:
            print(f"❌ Failed to stop video: {e}")
            return False
    
    def next_video(self):
        """Load and play next video"""
        if not self.video_files:
            return False
        
        next_index = (self.current_video_index + 1) % len(self.video_files)
        if self.load_video(video_index=next_index):
            return self.play_video()
        return False
    
    def previous_video(self):
        """Load and play previous video"""
        if not self.video_files:
            return False
        
        prev_index = (self.current_video_index - 1) % len(self.video_files)
        if self.load_video(video_index=prev_index):
            return self.play_video()
        return False
    
    def set_volume(self, volume):
        """Set video volume (0.0 to 1.0)"""
        if not self.video_available or not self.video_player:
            return False
        
        try:
            # Clamp volume between 0 and 1
            volume = max(0.0, min(1.0, volume))
            self.video_player.set_volume(volume)
            print(f"🔊 Volume set to: {int(volume * 100)}%")
            return True
        except Exception as e:
            print(f"❌ Failed to set volume: {e}")
            return False
    
    def get_position(self):
        """Get current playback position in seconds"""
        if not self.video_available or not self.video_player:
            return 0
        
        try:
            return self.video_player.get_pos()
        except:
            return 0
    
    def get_duration(self):
        """Get video duration in seconds"""
        if not self.video_available or not self.video_player:
            return 0
        
        try:
            return self.video_player.duration
        except:
            return 0
    
    def seek(self, position):
        """Seek to position in seconds"""
        if not self.video_available or not self.video_player:
            return False
        
        try:
            self.video_player.seek(position)
            print(f"⏩ Seeked to: {position:.1f}s")
            return True
        except Exception as e:
            print(f"❌ Failed to seek: {e}")
            return False
    
    def cleanup(self):
        """Clean up video resources"""
        if self.video_player:
            try:
                self.video_player.close()
                print("🎥 Video player closed")
            except:
                pass
        
        if self.video_available:
            try:
                pygame.mixer.quit()
                print("🎵 Pygame mixer closed")
            except:
                pass


