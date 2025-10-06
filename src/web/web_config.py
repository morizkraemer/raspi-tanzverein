#!/usr/bin/env python3
"""
Web Configuration Interface for Tanzen Button Control System
Simple Flask web frontend to configure button settings
"""

from flask import Flask, render_template, request, jsonify, redirect, url_for
import threading
import time

def create_app(button_controller, osc_manager, osc_client, video_controller=None):
    """Create Flask app with initialized components"""
    app = Flask(__name__)

    @app.route('/')
    def index():
        """Main configuration page"""
        video_status = button_controller.get_video_status() if button_controller else {'available': False}
        return render_template('index.html', 
                             current_path=osc_manager.get_button_path(),
                             current_delay=osc_manager.current_delay,
                             current_osc_off_delay=osc_manager.current_osc_off_delay,
                             button_enabled=button_controller.button_enabled,
                             button_mode=button_controller.button_mode,
                             available_paths=osc_manager.button_paths,
                             available_delays=osc_manager.delay_presets,
                             video_status=video_status)

    @app.route('/api/status')
    def api_status():
        """Get current system status"""
        video_status = button_controller.get_video_status() if button_controller else {'available': False}
        return jsonify({
            "button_enabled": button_controller.button_enabled,
            "button_mode": button_controller.button_mode,
            "current_scene": osc_manager.get_button_path(),
            "current_delay": osc_manager.current_delay,
            "current_osc_off_delay": osc_manager.current_osc_off_delay,
            "available_scenes": osc_manager.button_paths,
            "available_delays": osc_manager.delay_presets,
            "video_status": video_status
        })

    @app.route('/api/button', methods=['POST'])
    def api_button():
        """Enable/disable button"""
        data = request.get_json()
        enabled = data.get('enabled', True)
        
        button_controller.set_button_enabled(enabled)
        
        return jsonify({
            "success": True,
            "button_enabled": button_controller.button_enabled
        })

    @app.route('/api/path', methods=['POST'])
    def api_path():
        """Set QLC scene"""
        data = request.get_json()
        path_id = data.get('path_id')
        
        if path_id not in osc_manager.button_paths:
            return jsonify({"error": "Invalid scene ID"}), 400
        
        osc_manager.set_button_path(path_id)
        
        return jsonify({
            "success": True,
            "current_path": osc_manager.get_button_path()
        })

    @app.route('/api/timing', methods=['POST'])
    def api_timing():
        """Set timing in seconds"""
        data = request.get_json()
        block_delay_seconds = data.get('block_delay_seconds')
        osc_off_delay_seconds = data.get('osc_off_delay_seconds')
        
        if block_delay_seconds is None:
            return jsonify({"error": "Missing block_delay_seconds parameter"}), 400
        
        if osc_off_delay_seconds is None:
            return jsonify({"error": "Missing osc_off_delay_seconds parameter"}), 400
        
        if block_delay_seconds < 0 or osc_off_delay_seconds < 0:
            return jsonify({"error": "Delays cannot be negative"}), 400
        
        osc_manager.current_delay = block_delay_seconds
        osc_manager.current_osc_off_delay = osc_off_delay_seconds
        
        if block_delay_seconds == 0:
            print("Block delay set to: NO DELAY (immediate)")
        else:
            print(f"Block delay set to: {block_delay_seconds} seconds")
            
        if osc_off_delay_seconds == 0:
            print("Effect duration set to: NO DELAY (immediate)")
        else:
            print(f"Effect duration set to: {osc_off_delay_seconds} seconds")
        
        return jsonify({
            "success": True,
            "block_delay": osc_manager.current_delay,
            "osc_off_delay": osc_manager.current_osc_off_delay
        })

    @app.route('/api/led/<led_name>/<action>', methods=['POST'])
    def api_led(led_name, action):
        """Control LEDs"""
        if action == 'on':
            button_controller.turn_led(led_name, True)
        elif action == 'off':
            button_controller.turn_led(led_name, False)
        elif action == 'toggle':
            button_controller.toggle_led(led_name)
        else:
            return jsonify({"error": "Invalid action"}), 400
        
        return jsonify({"success": True})

    @app.route('/api/video/mode', methods=['POST'])
    def api_video_mode():
        """Set button mode"""
        data = request.get_json()
        mode = data.get('mode')
        
        if mode not in ['osc', 'video']:
            return jsonify({"error": "Invalid mode. Use 'osc' or 'video'"}), 400
        
        button_controller.set_button_mode(mode)
        
        return jsonify({
            "success": True,
            "mode": button_controller.button_mode
        })

    @app.route('/api/video/control', methods=['POST'])
    def api_video_control():
        """Control video playback"""
        data = request.get_json()
        action = data.get('action')
        
        if not video_controller or not video_controller.video_available:
            return jsonify({"error": "Video system not available"}), 400
        
        result = False
        if action == 'play':
            result = button_controller.play_video()
        elif action == 'pause':
            result = button_controller.pause_video()
        elif action == 'stop':
            result = button_controller.stop_video()
        elif action == 'next':
            result = button_controller.next_video()
        elif action == 'load':
            video_index = data.get('video_index')
            if video_index is not None:
                result = button_controller.load_video(video_index=video_index)
            else:
                result = button_controller.load_video()
        else:
            return jsonify({"error": "Invalid action"}), 400
        
        return jsonify({
            "success": result,
            "video_status": button_controller.get_video_status()
        })

    @app.route('/api/video/status')
    def api_video_status():
        """Get video status"""
        return jsonify({
            "video_status": button_controller.get_video_status() if button_controller else {'available': False}
        })

    return app

