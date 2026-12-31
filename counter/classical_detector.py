import cv2
import numpy as np

MIN_CONTOUR_AREA = 2500  # Minimum area (in pixels) to be considered a vehicle

class ClassicalDetector:
    def __init__(self):
        # MOG2 background subtractor handles shadows well
        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(history=500, varThreshold=50, detectShadows=True)
        
    def detect(self, frame):
        """
        Processes a frame using background subtraction to find moving blobs.
        
        Args:
            frame: OpenCV image array (BGR)
            
        Returns:
            rects: List of bounding boxes [x1, y1, x2, y2]
        """
        # Apply background subtraction
        fg_mask = self.bg_subtractor.apply(frame)
        
        # Shadows are marked as 127 (gray). Threshold them out so we only keep moving objects (255)
        _, fg_mask = cv2.threshold(fg_mask, 254, 255, cv2.THRESH_BINARY)
        
        # Morphological operations to clean up noise and fill holes
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel) # Remove small noise
        
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, kernel) # Fill holes inside blobs
        
        # Find contours
        contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        rects = []
        for contour in contours:
            if cv2.contourArea(contour) > MIN_CONTOUR_AREA:
                x, y, w, h = cv2.boundingRect(contour)
                rects.append([x, y, x + w, y + h])
                
        return rects
