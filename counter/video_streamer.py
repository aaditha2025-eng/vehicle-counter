import cv2
import threading
from counter.detector import VehicleDetector
from counter.tracker_utils import TrackState
from counter.line_counter import LineCounter

class VideoStreamer:
    def __init__(self, video_path, detector=None):
        self.video_path = video_path
        self.cap = cv2.VideoCapture(video_path)
        
        self.detector = detector if detector is not None else VehicleDetector()
        self.track_state = TrackState()
        self.line_counter = LineCounter(log_path="outputs/dashboard_events.csv")
        
        self.frame_count = 0
        self.is_running = True
        
        # Lock to ensure thread-safe read of stats
        self.lock = threading.Lock()
        
    def generate(self):
        """
        Generator that reads frames, processes them, and yields JPEG bytes for MJPEG streaming.
        """
        while self.is_running and self.cap.isOpened():
            ret, frame = self.cap.read()
            if not ret:
                # If streaming a video file, loop back to the beginning
                if isinstance(self.video_path, str):
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ret, frame = self.cap.read()
                if not ret:
                    self.is_running = False
                    break
                
            self.frame_count += 1
            
            # Process frame
            results = self.detector.track(frame)
            self.track_state.update(results)
            annotated_frame = results.plot()
            
            with self.lock:
                annotated_frame = self.line_counter.process_frame(annotated_frame, self.track_state)
            
            # Encode frame to JPEG
            ret, buffer = cv2.imencode('.jpg', annotated_frame)
            if not ret:
                continue
                
            frame_bytes = buffer.tobytes()
            
            # Yield the boundary and the image bytes
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                   
        self.cap.release()

    def get_stats(self):
        with self.lock:
            entries = self.line_counter.entries
            exits = self.line_counter.exits
        
        return {
            "entries": entries,
            "exits": exits,
            "occupancy": max(0, entries - exits)
        }
