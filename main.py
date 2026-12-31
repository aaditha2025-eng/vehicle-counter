import argparse
import cv2
import os
import time
from counter.detector import VehicleDetector
from counter.tracker_utils import TrackState
from counter.line_counter import LineCounter

def main():
    parser = argparse.ArgumentParser(description="Vehicle Counter Pipeline")
    parser.add_argument("video_path", type=str, help="Path to input video file")
    args = parser.parse_args()

    if not os.path.exists(args.video_path):
        print(f"Error: Video file not found: {args.video_path}")
        return

    # Ensure outputs directory exists
    os.makedirs("outputs", exist_ok=True)
    video_name = os.path.basename(args.video_path)
    output_path = os.path.join("outputs", f"tracked_{video_name}")

    cap = cv2.VideoCapture(args.video_path)
    if not cap.isOpened():
        print(f"Error: Could not open video {args.video_path}")
        return

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)

    # Use mp4v codec for mp4 files
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    print("Initializing YOLOv8 model (this may download weights on first run)...")
    detector = VehicleDetector()
    track_state = TrackState()
    line_counter = LineCounter(log_path=f"outputs/yolo_{video_name}.csv")

    print(f"Starting processing for {video_name}...")
    frame_count = 0
    start_time = time.time()

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_count += 1
        
        # Run detection and tracking
        results = detector.track(frame)
        
        # Update track state and get total unique IDs
        total_unique_ids = track_state.update(results)
        
        # Draw bounding boxes (Ultralytics has a built-in annotator which plots boxes and track IDs)
        annotated_frame = results.plot()

        # Apply line counting and buffer zone overlay
        annotated_frame = line_counter.process_frame(annotated_frame, track_state)

        # Write to output video
        out.write(annotated_frame)

        if frame_count % 30 == 0:
            print(f"Processed {frame_count} frames. Total unique vehicles tracked: {total_unique_ids}")

    cap.release()
    out.release()
    
    elapsed = time.time() - start_time
    avg_fps = frame_count / elapsed
    
    print(f"\nProcessing complete in {elapsed:.2f} seconds.")
    print(f"Output saved to {output_path}")
    print(f"Total unique vehicles tracked throughout the video: {track_state.get_total()}")
    print(f"Final Count - Entries: {line_counter.entries}, Exits: {line_counter.exits}")
    print(f"--> Average Pipeline Speed: {avg_fps:.2f} FPS <--\n")
    
    # --- DEBUG INFO ---
    print("\n--- Track Debug Stats ---")
    for tid, history in track_state.active_tracks.items():
        if history.centroids:
            min_y = min(c[1] for c in history.centroids)
            max_y = max(c[1] for c in history.centroids)
            print(f"Track ID {tid}: min_Y={min_y:.1f}, max_Y={max_y:.1f}, counted={history.counted}, age={history.age}")
    print("-------------------------\n")

if __name__ == '__main__':
    main()
