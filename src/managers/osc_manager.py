"""
OSC Manager System
Handles OSC message routing, path management, and delay presets
"""

class OSCManager:
    def __init__(self):
        # QLC Scene presets
        self.button_paths = {
            1: "Scene A",
            2: "Scene B", 
            3: "Scene C",
            4: "Scene D",
            5: "Scene E"
        }
        
        # Video control paths
        self.video_paths = {
            'play': '/video/play',
            'pause': '/video/pause',
            'stop': '/video/stop',
            'next': '/video/next',
            'load': '/video/load',
            'status': '/video/status'
        }
        
        # Delay presets
        self.delay_presets = {
            0: 0,     # No delay
            1: 30,    # 30 seconds
            2: 60,    # 1 minute
            3: 300,   # 5 minutes
            4: 1800,  # 30 minutes
            5: 3600,  # 1 hour
            6: 7200,  # 2 hours
        }
        
        # Current settings
        self.current_path = 1
        self.current_delay = 30  # Block delay (how long button is blocked)
        self.current_osc_off_delay = 30  # OSC off delay (when to send release message)
        
    def get_button_path(self):
        """Get current QLC scene"""
        return self.button_paths[self.current_path]
    
    def set_button_path(self, path_id):
        """Set QLC scene by ID (1-5)"""
        if path_id in self.button_paths:
            self.current_path = path_id
            print(f"QLC scene set to: {self.get_button_path()}")
            return True
        else:
            print(f"Invalid scene ID: {path_id}. Must be 1-5")
            return False
    
    def set_delay_preset(self, preset_id):
        """Set delay by preset ID (0-6)"""
        if preset_id in self.delay_presets:
            self.current_delay = self.delay_presets[preset_id]
            if self.current_delay == 0:
                print("Sleep delay set to: NO DELAY (immediate)")
            else:
                print(f"Sleep delay set to: {self.current_delay} seconds")
            return True
        else:
            print(f"Invalid delay preset: {preset_id}. Must be 0-6")
            return False
    
    def get_video_path(self, action):
        """Get video control OSC path"""
        return self.video_paths.get(action, f'/video/{action}')
    
    def handle_video_osc_command(self, button_controller, action, value=None):
        """Handle video OSC commands"""
        if not hasattr(button_controller, 'video_available') or not button_controller.video_available:
            print(f"🚫 Video OSC command '{action}' ignored - video system not available")
            return False
        
        print(f"🎬 Video OSC command: {action} = {value}")
        
        if action == 'play':
            return button_controller.play_video()
        elif action == 'pause':
            return button_controller.pause_video()
        elif action == 'stop':
            return button_controller.stop_video()
        elif action == 'next':
            return button_controller.next_video()
        elif action == 'load' and value is not None:
            # Load video by index
            try:
                index = int(value)
                return button_controller.load_video(video_index=index)
            except (ValueError, TypeError):
                print(f"🚫 Invalid video index: {value}")
                return False
        elif action == 'mode' and value is not None:
            # Switch button mode
            mode = str(value).lower()
            if mode in ['video', 'osc']:
                button_controller.set_button_mode(mode)
                return True
        else:
            print(f"🚫 Unknown video OSC command: {action}")
            return False
    
    def get_status(self):
        """Get current status"""
        return {
            'scene': self.get_button_path(),
            'delay': self.current_delay,
            'osc_off_delay': self.current_osc_off_delay,
            'scene_id': self.current_path,
            'video_paths': self.video_paths
        }
