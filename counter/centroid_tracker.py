import math
from counter.tracker_utils import TrackHistory

class CentroidTracker:
    def __init__(self, max_disappeared=10, max_distance=150):
        self.next_id = 1
        self.active_tracks = {} # mapping tid -> TrackHistory
        self.disappeared = {}   # mapping tid -> consecutive frames missing
        
        # Hyperparameters
        self.max_disappeared = max_disappeared
        self.max_distance = max_distance
        
    def update(self, rects):
        """
        Associates new bounding boxes with existing tracks based on minimum Euclidean distance.
        """
        if len(rects) == 0:
            for tid in list(self.disappeared.keys()):
                self.disappeared[tid] += 1
                if self.disappeared[tid] > self.max_disappeared:
                    self.deregister(tid)
            return
            
        input_centroids = []
        for x1, y1, x2, y2 in rects:
            cx = (x1 + x2) / 2
            cy = (y1 + y2) / 2
            input_centroids.append((cx, cy))
            
        if len(self.active_tracks) == 0:
            for i in range(len(input_centroids)):
                self.register(input_centroids[i])
        else:
            tids = list(self.active_tracks.keys())
            track_centroids = [self.active_tracks[t].centroids[-1] for t in tids]
            
            # Simple greedy matching
            used_rows = set()
            used_cols = set()
            
            for i, (tcx, tcy) in enumerate(track_centroids):
                best_dist = self.max_distance
                best_j = -1
                for j, (icx, icy) in enumerate(input_centroids):
                    if j in used_cols:
                        continue
                    dist = math.hypot(tcx - icx, tcy - icy)
                    if dist < best_dist:
                        best_dist = dist
                        best_j = j
                
                if best_j != -1:
                    # Found a match
                    tid = tids[i]
                    history = self.active_tracks[tid]
                    history.centroids.append(input_centroids[best_j])
                    history.age += 1
                    
                    # Prevent unbounded memory growth
                    if len(history.centroids) > 50:
                        history.centroids.pop(0)
                        
                    self.disappeared[tid] = 0
                    used_rows.add(i)
                    used_cols.add(best_j)
                    
            # Handle tracks that were not matched (disappeared)
            for i in range(len(track_centroids)):
                if i not in used_rows:
                    tid = tids[i]
                    self.disappeared[tid] += 1
                    if self.disappeared[tid] > self.max_disappeared:
                        self.deregister(tid)
                        
            # Handle new input bounding boxes that didn't match existing tracks
            for j in range(len(input_centroids)):
                if j not in used_cols:
                    self.register(input_centroids[j])

    def register(self, centroid):
        tid = self.next_id
        self.active_tracks[tid] = TrackHistory()
        self.active_tracks[tid].centroids.append(centroid)
        self.active_tracks[tid].age = 1
        self.disappeared[tid] = 0
        self.next_id += 1
        
    def deregister(self, tid):
        del self.active_tracks[tid]
        del self.disappeared[tid]
        
    def get_total(self):
        # We spawned 'next_id - 1' unique tracks so far
        return self.next_id - 1
