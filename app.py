import os
from flask import Flask, render_template, request, jsonify, Response
from werkzeug.utils import secure_filename
from counter.video_streamer import VideoStreamer
from counter.detector import VehicleDetector

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'videos'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Pre-load shared detector to avoid reloading PyTorch weights on every request
shared_detector = VehicleDetector()

# Global state to hold the current stream and configuration
current_streamer = None
app_config = {
    "total_slots": 0
}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload():
    global current_streamer, app_config
    
    if 'video' not in request.files:
        return jsonify({"error": "No video file provided"}), 400
        
    file = request.files['video']
    if file.filename == '':
        return jsonify({"error": "Empty filename"}), 400
        
    try:
        total_slots = int(request.form.get('total_slots', 0))
    except ValueError:
        return jsonify({"error": "Invalid total slots value"}), 400
        
    app_config["total_slots"] = total_slots
    
    # Save the file
    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], "uploaded_stream_video.mp4")
    file.save(filepath)
    
    # Stop existing stream if running
    if current_streamer is not None:
        current_streamer.is_running = False
        
    # Initialize new streamer
    current_streamer = VideoStreamer(filepath, detector=shared_detector)
    
    return jsonify({"success": True, "message": "Upload complete"}), 200

@app.route('/webcam', methods=['POST'])
def start_webcam():
    global current_streamer, app_config
    
    try:
        data = request.get_json()
        total_slots = int(data.get('total_slots', 100))
    except (ValueError, TypeError, AttributeError):
        total_slots = 100
        
    app_config["total_slots"] = total_slots
    
    if current_streamer is not None:
        current_streamer.is_running = False
        
    # Use 0 for default webcam, optionally add cv2.CAP_DSHOW for Windows
    import cv2
    # cv2.CAP_DSHOW forces DirectShow on Windows, which often loads the webcam much faster and safer
    current_streamer = VideoStreamer(0, detector=shared_detector) 
    
    return jsonify({"success": True, "message": "Webcam started"}), 200

@app.route('/video_feed')
def video_feed():
    global current_streamer
    if current_streamer is None:
        return "No video uploaded", 404
        
    return Response(current_streamer.generate(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/stats')
def stats():
    global current_streamer, app_config
    if current_streamer is None:
        return jsonify({
            "entries": 0,
            "exits": 0,
            "occupancy": 0,
            "total_slots": app_config["total_slots"],
            "available_slots": app_config["total_slots"]
        })
        
    stats = current_streamer.get_stats()
    available = app_config["total_slots"] - stats["occupancy"]
    
    return jsonify({
        "entries": stats["entries"],
        "exits": stats["exits"],
        "occupancy": stats["occupancy"],
        "total_slots": app_config["total_slots"],
        "available_slots": max(0, available)
    })

if __name__ == '__main__':
    # Run the Flask server
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=True)
