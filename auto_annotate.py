import os
import cv2
import glob
from ultralytics import YOLO

# --- Configuration ---
INPUT_DIRS = ['dataset/processed_clips', 'dataset/trimmed_clips']
OUTPUT_IMG_DIR = 'dataset/yolo_training_data/images'
OUTPUT_LBL_DIR = 'dataset/yolo_training_data/labels'

# Extract 1 frame every 30 frames (approx 1 frame per second for a 30fps video)
FRAME_INTERVAL = 30  

# Ensure output directories exist
os.makedirs(OUTPUT_IMG_DIR, exist_ok=True)
os.makedirs(OUTPUT_LBL_DIR, exist_ok=True)

print("Loading pre-trained YOLOv8 model for auto-annotation...")
model = YOLO('yolov8n.pt')

# COCO classes for vehicles: 2: car, 3: motorcycle, 5: bus, 7: truck
VEHICLE_CLASSES = [2, 3, 5, 7]

videos = []
for d in INPUT_DIRS:
    videos.extend(glob.glob(os.path.join(d, '*.mp4')))

if not videos:
    print(f"No videos found in {INPUT_DIRS}. Run a downloader script first!")
    exit()

total_frames_processed = 0
images_saved = 0

print("\nStarting Auto-Annotation Engine...")
for video_path in videos:
    print(f"Extracting & Annotating: {os.path.basename(video_path)}...")
    cap = cv2.VideoCapture(video_path)
    
    vid_frame_idx = 0
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
            
        # Only process 1 frame every second to prevent creating 100,000 near-identical images
        if vid_frame_idx % FRAME_INTERVAL == 0:
            
            # Let the AI detect the vehicles
            results = model.predict(frame, classes=VEHICLE_CLASSES, verbose=False)
            boxes = results[0].boxes
            
            # If the AI found at least 1 vehicle, save it to the dataset!
            if len(boxes) > 0:
                # 1. Save the Image
                img_name = f"frame_{images_saved:05d}.jpg"
                img_path = os.path.join(OUTPUT_IMG_DIR, img_name)
                cv2.imwrite(img_path, frame)
                
                # 2. Save the YOLO Label (.txt)
                lbl_name = f"frame_{images_saved:05d}.txt"
                lbl_path = os.path.join(OUTPUT_LBL_DIR, lbl_name)
                
                with open(lbl_path, 'w') as f:
                    for box in boxes:
                        # YOLO requires normalized coordinates (0.0 to 1.0)
                        # xywhn gives [x_center, y_center, width, height]
                        x, y, w, h = box.xywhn[0].tolist()
                        
                        # We map ALL vehicle types (cars, trucks, etc) to a single class: "0"
                        # This forces the new AI model to become a master at counting "Vehicles" generally
                        class_id = 0 
                        f.write(f"{class_id} {x:.6f} {y:.6f} {w:.6f} {h:.6f}\n")
                
                images_saved += 1
                
        vid_frame_idx += 1
        total_frames_processed += 1
        
    cap.release()

print(f"\n==================================================")
print(f"🎉 Auto-Annotation Complete! 🎉")
print(f"Processed {total_frames_processed} video frames.")
print(f"Successfully generated a custom training dataset of {images_saved} images & labels!")
print(f"Images saved to: {OUTPUT_IMG_DIR}")
print(f"Labels saved to: {OUTPUT_LBL_DIR}")
print(f"==================================================")
