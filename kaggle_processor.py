import os
import sys
import glob
import zipfile
import subprocess
import shutil
import csv
import json
import cv2

def get_video_info(filepath):
    """Uses ffprobe to extract resolution, duration, and FPS"""
    cmd = [
        'ffprobe', '-v', 'error', '-select_streams', 'v:0',
        '-show_entries', 'stream=width,height,duration,r_frame_rate',
        '-of', 'json', f'"{filepath}"'
    ]
    try:
        # Use string for shell=True on Windows to avoid path issues
        res = subprocess.run(" ".join(cmd), capture_output=True, text=True, shell=True)
        data = json.loads(res.stdout)
        stream = data.get('streams', [{}])[0]
        w = stream.get('width')
        h = stream.get('height')
        d = float(stream.get('duration', 0))
        fps_str = stream.get('r_frame_rate', '0/1')
        num, den = fps_str.split('/')
        fps = float(num) / float(den) if float(den) != 0 else 0
        return w, h, d, fps
    except Exception as e:
        return None, None, 0, 0

def find_kaggle_zips():
    """Searches common download directories for dataset zips."""
    user_home = os.path.expanduser('~')
    search_dirs = [
        os.getcwd(),
        os.path.join(user_home, 'Downloads'),
        os.path.join(user_home, 'Desktop')
    ]
    
    # Common words in Kaggle traffic dataset zips
    keywords = ['traffic', 'vehicle', 'highway', 'road', 'archive']
    
    found_zips = []
    for d in search_dirs:
        if not os.path.exists(d): continue
        for z in glob.glob(os.path.join(d, '*.zip')):
            basename = os.path.basename(z).lower()
            if any(k in basename for k in keywords):
                if z not in found_zips:
                    found_zips.append(z)
                    
    return found_zips

def process_kaggle_zips():
    zips = find_kaggle_zips()
    if not zips:
        print("No matching Kaggle zips found in root, Downloads, or Desktop.")
        return

    os.makedirs('dataset/kaggle_raw', exist_ok=True)
    os.makedirs('dataset/processed_clips', exist_ok=True)
    
    csv_path = 'dataset/sources.csv'
    file_exists = os.path.exists(csv_path)
    
    total_zip_size = sum(os.path.getsize(z) for z in zips)
    print(f"Found {len(zips)} zip files matching dataset patterns.")
    print(f"Total zip size: {total_zip_size / (1024*1024):.1f} MB.")
    print("Note: The script will NOT delete these zips. You can delete them manually later.\n")

    videos_processed = []

    # Use 'a' to append to the sources.csv we made for the YouTube clips
    with open(csv_path, mode='a', newline='', encoding='utf-8') as csvfile:
        # Schema from the previous script
        fieldnames = ['filename', 'title', 'channel', 'url']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()

        for z in zips:
            dataset_name = os.path.splitext(os.path.basename(z))[0]
            if dataset_name == 'archive':
                dataset_name = f"kaggle_dataset_{len(videos_processed)}"
            
            extract_dir = os.path.join('dataset/kaggle_raw', dataset_name)
            os.makedirs(extract_dir, exist_ok=True)
            
            print(f"\n==================================================")
            print(f"Extracting {os.path.basename(z)} -> {extract_dir}")
            try:
                with zipfile.ZipFile(z, 'r') as zip_ref:
                    zip_ref.extractall(extract_dir)
            except Exception as e:
                print(f"Failed to extract {z}: {e}")
                continue

            # Parse Kaggle Metadata if it exists for citations
            metadata_file = os.path.join(extract_dir, 'dataset-metadata.json')
            url = f"https://kaggle.com/datasets/{dataset_name}"
            license_note = "Kaggle License (Unknown)"
            title = dataset_name
            
            if os.path.exists(metadata_file):
                try:
                    with open(metadata_file, 'r', encoding='utf-8') as mf:
                        md = json.load(mf)
                        title = md.get('title', title)
                        url = md.get('id', url)
                        if not url.startswith('http'):
                            url = f"https://www.kaggle.com/datasets/{url}"
                        license_note = md.get('licenses', [{}])[0].get('name', license_note)
                except:
                    pass

            # Inventory videos
            videos = []
            for ext in ('*.mp4', '*.avi', '*.mov', '*.mkv'):
                videos.extend(glob.glob(os.path.join(extract_dir, '**', ext), recursive=True))

            if not videos:
                print(f"\n[FLAG] Dataset '{dataset_name}' contains NO videos! (Likely an image-only dataset).")
                print("Skipping video processing for this folder.")
                continue
                
            print(f"\nInventory for {dataset_name}:")
            print(f"{'Filename':<30} | {'Res':<10} | {'FPS':<5} | {'Duration'}")
            print("-" * 65)

            for i, v in enumerate(videos, 1):
                basename = os.path.basename(v)
                w, h, d, fps = get_video_info(v)
                if w is None:
                    print(f"{basename[:30]:<30} | {'ERROR':<10} | {'-':<5} | -")
                    continue
                    
                print(f"{basename[:30]:<30} | {w}x{h:<5} | {fps:<5.1f} | {d:.1f}s")
                
                # Trim or copy
                processed_filename = f"{dataset_name}_segment_{i:02d}.mp4"
                processed_path = os.path.join('dataset/processed_clips', processed_filename)
                
                if d > 120:
                    print(f"  -> Trimming > 2min video to 60s...")
                    cmd = f'ffmpeg -y -ss 00:00:10 -i "{v}" -t 00:01:00 -c copy "{processed_path}"'
                    subprocess.run(cmd, capture_output=True, shell=True)
                else:
                    print(f"  -> Copying (<= 2min)...")
                    shutil.copy(v, processed_path)
                    
                videos_processed.append(processed_path)
                
                # Log citation
                writer.writerow({
                    'filename': processed_filename,
                    'title': title,
                    'channel': f"License: {license_note}",
                    'url': url
                })
            
            # Save CSV changes after each dataset
            csvfile.flush()

    # Sanity Check
    if videos_processed:
        test_vid = videos_processed[0]
        print(f"\n==================================================")
        print(f"--- Sanity Check on {os.path.basename(test_vid)} ---")
        cap = cv2.VideoCapture(test_vid)
        if not cap.isOpened():
            print("ERROR: Could not open video with OpenCV VideoCapture.")
        else:
            ret, frame = cap.read()
            if ret:
                h, w = frame.shape[:2]
                fps = cap.get(cv2.CAP_PROP_FPS)
                print(f"SUCCESS: Read first frame correctly.")
                print(f"OpenCV Reports -> Resolution: {w}x{h}, FPS: {fps:.2f}")
                print("This format is perfectly compatible with the YOLOv8 and MOG2 pipelines!")
            else:
                print("ERROR: Opened video but failed to read the first frame.")
        cap.release()
    else:
        print("\nNo valid videos were processed to sanity check.")

if __name__ == '__main__':
    process_kaggle_zips()
