import argparse
import cv2
import os
import time
from counter.classical_detector import ClassicalDetector
from counter.centroid_tracker import CentroidTracker
from counter.line_counter import LineCounter

def main():
    parser = argparse.ArgumentParser(description="Classical CV Vehicle Counter Pipeline")
    parser.add_argument("video_path", type=str, help="Path to input video file")
    args = parser.parse_args()

    if not os.path.exists(args.video_path):
        print(f"Error: Video file not found: {args.video_path}")
        return

    os.makedirs("outputs", exist_ok=True)
    video_name = os.path.basename(args.video_path)
    output_path = os.path.join("outputs", f"tracked_baseline_{video_name}")

    cap = cv2.VideoCapture(args.video_path)
    if not cap.isOpened():
        print(f"Error: Could not open video {args.video_path}")
        return

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    print("Initializing Classical Computer Vision pipeline...")
    detector = ClassicalDetector()
    tracker = CentroidTracker()
    line_counter = LineCounter(log_path=f"outputs/baseline_{video_name}.csv")

    print(f"Starting processing for {video_name}...")
    frame_count = 0
    start_time = time.time()

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_count += 1
        
        # Run classical detection
        rects = detector.detect(frame)
        
        # Run centroid tracking
        tracker.update(rects)
        
        # Draw bounding boxes
        for x1, y1, x2, y2 in rects:
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 255), 2)
            
        for tid, history in tracker.active_tracks.items():
            cx, cy = history.centroids[-1]
            cv2.putText(frame, f"ID: {tid}", (int(cx), int(cy) - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)
        
        # Apply line counting logic
        annotated_frame = line_counter.process_frame(frame, tracker)

        # Write to output video
        out.write(annotated_frame)

        if frame_count % 30 == 0:
            print(f"Processed {frame_count} frames. Total unique vehicles tracked: {tracker.get_total()}")

    cap.release()
    out.release()
    
    elapsed = time.time() - start_time
    avg_fps = frame_count / elapsed
    
    print(f"\nProcessing complete in {elapsed:.2f} seconds.")
    print(f"Output saved to {output_path}")
    print(f"Total unique vehicles tracked throughout the video: {tracker.get_total()}")
    print(f"Final Count - Entries: {line_counter.entries}, Exits: {line_counter.exits}")
    print(f"--> Average Pipeline Speed: {avg_fps:.2f} FPS <--\n")

if __name__ == '__main__':
    main()
