import cv2
import math
import csv
import os

# --- Configuration Constants ---
# Use percentages so the lines are always perfectly centered regardless of video size
LINE_ENTRY_RATIO = 0.4  # 40% of the screen width
LINE_EXIT_RATIO = 0.6   # 60% of the screen width
MIN_TRACK_AGE_FRAMES = 6 # Minimum frames a track must exist before being counted

# De-duplication settings
DUPLICATE_DIST_THRESHOLD = 150 # Max pixel distance to consider simultaneous tracks as the same vehicle
DUPLICATE_FRAME_WINDOW = 30    # Lookback window to check for recent counts
# -------------------------------

class LineCounter:
    def __init__(self, log_path="outputs/crossing_events.csv"):
        self.entries = 0
        self.exits = 0
        self.logged_skipped_ids = set() # To prevent spamming the console with same ID
        self.frame_count = 0
        self.recent_counts = [] # List of tuples: (frame_number, centroid_x, centroid_y)
        self.log_path = log_path
        
        # Initialize CSV header if file doesn't exist or is empty
        os.makedirs(os.path.dirname(self.log_path), exist_ok=True)
        if not os.path.exists(self.log_path) or os.path.getsize(self.log_path) == 0:
            with open(self.log_path, mode='w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(["Frame", "TrackID", "Direction"])

    def process_frame(self, frame, track_state):
        """
        Checks tracks for buffer zone crossing and draws the counting interface.
        """
        self.frame_count += 1
        
        # Draw the buffer zone lines (dynamically centered based on video size)
        height, width = frame.shape[:2]
        
        line_left_x = int(width * LINE_ENTRY_RATIO)
        line_right_x = int(width * LINE_EXIT_RATIO)
        
        cv2.line(frame, (line_left_x, 0), (line_left_x, height), (255, 0, 0), 2)
        cv2.line(frame, (line_right_x, 0), (line_right_x, height), (0, 0, 255), 2)
        
        # In this video, cars driving Left-to-Right are ENTERING. 
        # Cars driving Right-to-Left are EXITING.
        cv2.putText(frame, "Entry (L->R)", (line_left_x - 120, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 2)
        cv2.putText(frame, "Exit (R->L)", (line_right_x + 10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)

        # Process active tracks for line crossings
        for tid, history in track_state.active_tracks.items():
            if history.counted:
                continue
                
            # Must have at least two points to determine direction
            if len(history.centroids) < 2:
                continue

            current_x, current_y = history.centroids[-1]

            # Track which frames this vehicle was seen left/right of the lines
            if not hasattr(history, 'first_frame_left'):
                history.first_frame_left = None
                history.first_frame_right = None
            
            if current_x < line_left_x:
                if history.first_frame_left is None:
                    history.first_frame_left = self.frame_count
                
            if current_x > line_right_x:
                if history.first_frame_right is None:
                    history.first_frame_right = self.frame_count

            crossed_exit = False
            crossed_entry = False

            # Robust buffer zone traversal check
            if history.first_frame_left is not None and history.first_frame_right is not None:
                # If it was left of the entry line BEFORE it was right of the exit line (Left-to-Right)
                if history.first_frame_left < history.first_frame_right:
                    crossed_entry = True  # FLIPPED: L->R is now Entry
                # If it was right of the exit line BEFORE it was left of the entry line (Right-to-Left)
                elif history.first_frame_right < history.first_frame_left:
                    crossed_exit = True   # FLIPPED: R->L is now Exit

            if crossed_exit or crossed_entry:
                # Fix B: Track age check
                if history.age < MIN_TRACK_AGE_FRAMES:
                    if tid not in self.logged_skipped_ids:
                        print(f"DEBUG: Skipped counting track ID {tid} due to age ({history.age} < {MIN_TRACK_AGE_FRAMES})")
                        self.logged_skipped_ids.add(tid)
                    continue

                # Fix C: Spatial de-duplication for overlapping tracks
                is_duplicate = False
                for rc_frame, rc_cx, rc_cy in self.recent_counts:
                    if (self.frame_count - rc_frame) <= DUPLICATE_FRAME_WINDOW:
                        dist = math.hypot(current_x - rc_cx, current_y - rc_cy)
                        if dist < DUPLICATE_DIST_THRESHOLD:
                            is_duplicate = True
                            print(f"DEBUG: Track {tid} suppressed as duplicate (dist {dist:.1f}px < {DUPLICATE_DIST_THRESHOLD}px)")
                            break
                
                # Clean up old recent counts
                self.recent_counts = [rc for rc in self.recent_counts if (self.frame_count - rc[0]) <= DUPLICATE_FRAME_WINDOW]

                if not is_duplicate:
                    direction = ""
                    if crossed_exit:
                        self.exits += 1
                        direction = "EXIT"
                    elif crossed_entry:
                        self.entries += 1
                        direction = "ENTRY"
                    
                    self.recent_counts.append((self.frame_count, current_x, current_y))
                    print(f"Counted track ID {tid}. Entries: {self.entries}, Exits: {self.exits}")
                    
                    # Log event to CSV
                    with open(self.log_path, mode='a', newline='') as f:
                        writer = csv.writer(f)
                        writer.writerow([self.frame_count, tid, direction])
                
                # Always mark as counted to prevent further processing
                history.counted = True

        # Overlay running totals
        occupancy = max(0, self.entries - self.exits)
        overlay_text = f"Entries: {self.entries} | Exits: {self.exits} | Current Occupancy: {occupancy}"
        cv2.putText(frame, overlay_text, (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 3)

        return frame
