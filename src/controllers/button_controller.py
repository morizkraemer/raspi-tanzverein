"""
Button Controller System
Handles GPIO button input, LED control, and OSC messaging
Coordinates with VideoController for video playback
"""

import time
import threading
from pythonosc.udp_client import SimpleUDPClient
from .led_controller import LEDController

class ButtonController:
    def __init__(self, gpio, button_pin, osc_client, osc_manager, led_controller, video_controller=None):
        self.gpio = gpio
        self.button_pin = button_pin
        self.osc_client = osc_client
        self.osc_manager = osc_manager
        
        # State
        self.button_pressed = False
        self.button_enabled = True
        self.is_button_blocked = False
        
        # Setup GPIO
        self.gpio.setup(self.button_pin, self.gpio.IN, pull_up_down=self.gpio.PUD_UP)

        # Setup controllers
        self.led_controller = led_controller
        self.video_controller = video_controller
        
        # Button mode: 'osc' or 'video'
        self.button_mode = 'osc'  # Default to OSC mode
        
        print(f"🎮 ButtonController initialized - Video available: {self.video_controller.video_available if self.video_controller else False}")
    
    def set_button_enabled(self, enabled):
        """Enable or disable button functionality"""
        self.button_enabled = enabled
        print(f"Button functionality {'ENABLED' if enabled else 'DISABLED'}")
        
        # Set LED state based on button enabled status and current mode
        if self.button_mode == 'video':
            self._update_video_leds()
        else:
            # OSC mode LED behavior
            if enabled:
                self.led_controller.switch_red_led(False)  # Red LED off when enabled
                self.led_controller.switch_green_led(True)  # Green LED on when enabled
            else:
                self.led_controller.switch_red_led(True)   # Red LED on when disabled
                self.led_controller.switch_green_led(False) # Green LED off when disabled
    
    def set_button_mode(self, mode):
        """Set button mode: 'osc' or 'video'"""
        if mode in ['osc', 'video']:
            self.button_mode = mode
            print(f"🔄 Button mode set to: {mode.upper()}")
            
            # Update LED feedback based on mode
            if mode == 'video':
                self._update_video_leds()
            else:
                # Return to OSC mode LED behavior
                if self.button_enabled:
                    self.led_controller.switch_green_led(True)
                    self.led_controller.switch_red_led(False)
        else:
            print(f"❌ Invalid button mode: {mode}. Use 'osc' or 'video'")
    
    def get_video_status(self):
        """Get current video status"""
        if not self.video_controller:
            return {'available': False, 'mode': self.button_mode}
        
        status = self.video_controller.get_status()
        status['mode'] = self.button_mode
        return status
    
    # Video control methods - delegate to VideoController
    def load_video(self, video_path=None, video_index=None):
        """Load a video file"""
        if not self.video_controller:
            print("❌ Video controller not available")
            self.led_controller.blink_red_led(times=3, blink_rate=0.2)
            return False
        
        result = self.video_controller.load_video(video_path, video_index)
        if result:
            self._update_video_leds()
        else:
            self.led_controller.blink_red_led(times=5, blink_rate=0.1)
        return result
    
    def play_video(self):
        """Play the current video"""
        if not self.video_controller:
            return False
        
        result = self.video_controller.play_video()
        if result:
            self._update_video_leds()
        return result
    
    def pause_video(self):
        """Pause the current video"""
        if not self.video_controller:
            return False
        
        result = self.video_controller.pause_video()
        if result:
            self._update_video_leds()
        return result
    
    def stop_video(self):
        """Stop the current video"""
        if not self.video_controller:
            return False
        
        result = self.video_controller.stop_video()
        if result:
            self._update_video_leds()
        return result
    
    def next_video(self):
        """Load and play next video"""
        if not self.video_controller:
            return False
        
        result = self.video_controller.next_video()
        if result:
            self._update_video_leds()
        return result
    
    def _update_video_leds(self):
        """Update LED status based on video state"""
        if self.button_mode != 'video' or not self.video_controller:
            return
        
        video_status = self.video_controller.get_status()
        video_state = video_status['state']
            
        if video_state == "playing":
            # Green solid: playing
            self.led_controller.switch_green_led(True)
            self.led_controller.switch_red_led(False)
        elif video_state == "paused":
            # Green blinking: paused
            self.led_controller.switch_red_led(False)
            self.led_controller.blink_green_led(duration=float('inf'), blink_rate=0.5)
        else:  # stopped or no video
            # Red solid: stopped
            self.led_controller.switch_green_led(False)
            self.led_controller.switch_red_led(True)
    
    def process_button(self):
        """Process button input - call this in main loop"""
        current_state = self.gpio.input(self.button_pin)
        
        # Detect button press (transition from HIGH to LOW)
        if current_state == self.gpio.LOW and not self.button_pressed:
            self.button_pressed = True
            self._handle_button_press()
    
        # Detect button release (transition from LOW to HIGH)
        elif current_state == self.gpio.HIGH and self.button_pressed:
            self.button_pressed = False
            print("Button released, ready for next press")
    
    def _handle_button_press(self):
        """Handle button press sequence"""
        print("Button pressed!")

        if not self.button_enabled or self.is_button_blocked:
            self.led_controller.blink_red_led(blink_rate=0.2, times=3)
            print("Button functionality disabled or blocked - showing red blink feedback")
            return
        
        # Handle based on current mode
        if self.button_mode == 'video':
            self._handle_video_button_press()
        else:
            self._handle_osc_button_press()
    
    def _handle_osc_button_press(self):
        """Handle button press in OSC mode (original functionality)"""
        # Get current OSC path from manager
        osc_path = self.osc_manager.get_button_path()
        
        # Send OSC message to current path
        self.osc_client.send_message(osc_path, 1)
        print(f"Sent OSC: {osc_path} = 1")
        
        # Start effect duration timer in a separate thread
        effect_thread = threading.Thread(target=self._run_effect_duration, args=(osc_path,), daemon=True)
        effect_thread.start()
        
        # Start block timer in a separate thread
        block_delay = self.osc_manager.current_delay
        if block_delay > 0:
            self.is_button_blocked = True
            print(f"Blocking button for {block_delay} seconds...")
            block_thread = threading.Thread(target=self._run_block_timer, args=(block_delay,), daemon=True)
            block_thread.start()
        else:
            print("No block delay - immediate release")
    
    def _handle_video_button_press(self):
        """Handle button press in video mode"""
        if not self.video_controller or not self.video_controller.video_available:
            print("❌ Video system not available")
            self.led_controller.blink_red_led(times=3, blink_rate=0.2)
            return
        
        video_status = self.video_controller.get_status()
        
        # Load video if none loaded
        if not video_status['current_video'] and video_status['video_count'] > 0:
            if self.load_video():
                self.play_video()
            return
        
        # Cycle through states: stopped -> playing -> paused -> stopped
        current_state = video_status['state']
        if current_state == "stopped":
            self.play_video()
        elif current_state == "playing":
            self.pause_video()
        elif current_state == "paused":
            self.stop_video()
        
        print(f"🎥 Video state: {self.video_controller.get_status()['state']}")
    
    def _run_block_timer(self, block_delay):
        """Run block timer in separate thread"""
        # During block: green off, red on (blocked state)
        self.led_controller.switch_green_led(False)
        self.led_controller.switch_red_led(True)
        time.sleep(block_delay)
        self.is_button_blocked = False
        
        # After block: restore to enabled state (green on, red off)
        if self.button_enabled:
            if self.button_mode == 'video':
                self._update_video_leds()
            else:
                self.led_controller.switch_green_led(True)
                self.led_controller.switch_red_led(False)
        print("Button unblocked - LEDs restored to enabled state.")
    
    def _run_effect_duration(self, osc_path):
        """Run effect duration timer in separate thread"""
        osc_off_delay = self.osc_manager.current_osc_off_delay
        self.led_controller.blink_green_led(duration=self.osc_manager.current_osc_off_delay, blink_rate=0.4)
        if osc_off_delay > 0:
            print(f"Effect duration: {osc_off_delay} seconds...")
            time.sleep(osc_off_delay)

        else:
            print("No effect duration - ending immediately")
            
        self.osc_client.send_message(osc_path, 0)
        print(f"Sent OSC: {osc_path} = 0")
    
    def cleanup(self):
        """Clean up resources"""
        # Clean up video controller
        if self.video_controller:
            self.video_controller.cleanup()
        
        self.led_controller.switch_all_leds(False)
        print("Button controller cleaned up")