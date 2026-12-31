class TrackHistory:
    def __init__(self):
        self.centroids = []  # List of (x, y) tuples
        self.age = 0         # Consecutive frames seen
        self.counted = False # Whether this track has been counted

class TrackState:
    def __init__(self):
        """
        Maintains the state of tracked objects across frames.
        """
        self.unique_track_ids = set()
        self.active_tracks = {} # track_id -> TrackHistory
        
    def update(self, results):
        """
        Updates the track state with new results from the current frame.
        
        Args:
            results: Ultralytics Results object
            
        Returns:
            int: The current count of unique tracked IDs
        """
        if results.boxes is not None and results.boxes.id is not None:
            track_ids = results.boxes.id.int().cpu().tolist()
            boxes = results.boxes.xyxy.cpu().tolist()
            
            for tid, box in zip(track_ids, boxes):
                self.unique_track_ids.add(tid)
                
                # Calculate centroid
                x1, y1, x2, y2 = box
                cx = (x1 + x2) / 2
                cy = (y1 + y2) / 2
                
                if tid not in self.active_tracks:
                    self.active_tracks[tid] = TrackHistory()
                
                history = self.active_tracks[tid]
                history.centroids.append((cx, cy))
                history.age += 1
                
                # Limit history length to prevent memory leaks
                if len(history.centroids) > 50:
                    history.centroids.pop(0)
                    
        return len(self.unique_track_ids)
        
    def get_total(self):
        """
        Returns the total number of unique track IDs seen so far.
        """
        return len(self.unique_track_ids)
