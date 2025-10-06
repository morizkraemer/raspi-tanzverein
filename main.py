#!/usr/bin/env python3
"""
Main System - Clean architecture for GPIO button control with OSC
"""

import time
import threading
import os
from pythonosc.udp_client import SimpleUDPClient

from src.gpio.gpio_handler import GPIO, setup_gpio
from src.controllers.button_controller import ButtonController
from src.controllers.video_controller import VideoController
from src.managers.osc_manager import OSCManager
from src.controllers.led_controller import LEDController
from src.web.web_config import create_app

# Configuration
IP = "127.0.0.1"
OUT_PORT = 7700
WEB_PORT = 3002

# Pin definitions
BUTTON_PIN = 16
LED_PINS = {
    "led_green": 26,  # First LED
    "led_red": 13   # Second LED
}


# OSC receiving removed - button functions remain configurable

def initialize_system():
    """Initialize the button control system"""
    # Initialize GPIO (automatically uses real or mock GPIO)
    GPIO.setmode(GPIO.BCM)
    setup_gpio()
    
    # Initialize OSC client
    osc_client = SimpleUDPClient(IP, OUT_PORT)
    
    # Create videos folder if it doesn't exist
    video_folder = "videos"
    if not os.path.exists(video_folder):
        os.makedirs(video_folder)
        print(f"📁 Created video folder: {video_folder}")
    
    # Initialize system components
    osc_manager = OSCManager()
    led_controller = LEDController(GPIO, LED_PINS)
    video_controller = VideoController(video_folder)
    button_controller = ButtonController(GPIO, BUTTON_PIN, osc_client, osc_manager, led_controller, video_controller)
    
    return button_controller, osc_manager, osc_client, video_controller

def run_button_loop(button_controller):
    """Run the button processing loop in a separate thread"""
    while True:
        button_controller.process_button()
        time.sleep(0.1)

def main():
    print("🚀 Starting Tanzen Button Control System...")
    
    # Initialize the system
    button_controller, osc_manager, osc_client, video_controller = initialize_system()
    
    # Create Flask app with initialized components
    app = create_app(button_controller, osc_manager, osc_client, video_controller)
    
    print("✅ System ready!")
    print("📋 Button Configuration:")
    print(f"   Current Path: {osc_manager.get_button_path()}")
    print(f"   Current Delay: {osc_manager.current_delay} seconds")
    print(f"   Button Status: {'ENABLED' if button_controller.button_enabled else 'DISABLED'}")
    print(f"   Button Mode: {button_controller.button_mode.upper()}")
    print("📡 OSC Sending: Button presses send to configured path")
    
    # Video system status
    video_status = button_controller.get_video_status()
    print("🎥 Video System:")
    print(f"   Available: {'YES' if video_status['available'] else 'NO'}")
    if video_status['available']:
        print(f"   Video Files: {video_status['video_count']}")
        if video_status['current_video']:
            print(f"   Current Video: {video_status['current_video']}")
    
    print(f"🌐 Web Interface: http://localhost:{WEB_PORT}")
    print("-" * 50)
    
    # Start button processing in a separate thread
    button_thread = threading.Thread(target=run_button_loop, args=(button_controller,), daemon=True)
    button_thread.start()
    
    try:
        # Start the web interface (this will block)
        app.run(host='0.0.0.0', port=WEB_PORT, debug=False)
        
    except KeyboardInterrupt:
        print("\n🛑 Shutting down...")
        button_controller.cleanup()
        GPIO.cleanup()
        print("✅ System stopped.")


if __name__ == "__main__":
    main()
