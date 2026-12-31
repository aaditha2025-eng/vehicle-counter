from ultralytics import YOLO
from counter.config import CONFIDENCE_THRESHOLD, VEHICLE_CLASSES, TRACKER_TYPE

class VehicleDetector:
    def __init__(self, model_path="yolov8s.pt"):
        """
        Initializes the YOLOv8 model for vehicle detection.
        """
        self.model = YOLO(model_path)
        
    def track(self, frame):
        """
        Runs the YOLOv8 tracking pipeline on a single frame.
        
        Args:
            frame: OpenCV image array (BGR)
            
        Returns:
            results: Ultralytics Results object containing tracked boxes
        """
        results = self.model.track(
            frame,
            persist=True,
            classes=VEHICLE_CLASSES,
            conf=CONFIDENCE_THRESHOLD,
            tracker=TRACKER_TYPE,
            verbose=False
        )
        return results[0]
