import os
import glob
import zipfile
import subprocess
import sys

def process_kaggle_datasets():
    # 1. Unzip Kaggle datasets
    zip_files = glob.glob("*.zip")
    extract_dir = "dataset/kaggle"
    os.makedirs(extract_dir, exist_ok=True)
    
    if not zip_files:
        print("No .zip files found in the current directory.")
        return
        
    for zip_file in zip_files:
        print(f"\nExtracting {zip_file}...")
        try:
            with zipfile.ZipFile(zip_file, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)
        except Exception as e:
            print(f"Error extracting {zip_file}: {e}")
            
    # 2. Find all videos in the extracted folders
    video_extensions = ('*.mp4', '*.avi', '*.mkv', '*.mov')
    videos = []
    for ext in video_extensions:
        videos.extend(glob.glob(f"{extract_dir}/**/{ext}", recursive=True))
        
    if not videos:
        print("No video files found in the extracted datasets.")
        return
        
    print(f"\nFound {len(videos)} videos to process.")
    
    # 3. Process each video through both pipelines
    for i, video in enumerate(videos, 1):
        print(f"\n{'='*60}")
        print(f"Processing Video {i}/{len(videos)}: {video}")
        print(f"{'='*60}")
        
        # Run YOLOv8 Pipeline
        print("\n--- Running YOLOv8 Pipeline ---")
        yolo_result = subprocess.run([sys.executable, "main.py", video])
        if yolo_result.returncode != 0:
            print("YOLOv8 pipeline encountered an error.")
            
        # Run Classical Pipeline
        print("\n--- Running Classical CV Baseline ---")
        classical_result = subprocess.run([sys.executable, "baseline_main.py", video])
        if classical_result.returncode != 0:
            print("Classical CV pipeline encountered an error.")
            
    print("\nBatch processing complete! All annotated videos and CSV logs are in the 'outputs/' folder.")

if __name__ == '__main__':
    process_kaggle_datasets()
