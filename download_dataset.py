import os
import sys
import subprocess
import csv
import json
import shutil

# 1. Ensure dependencies are met
def ensure_dependencies():
    print("Checking dependencies...")
    try:
        import yt_dlp
    except ImportError:
        print("yt-dlp not found, installing via pip...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-U", "yt-dlp"])
    
    # Check if ffmpeg is accessible. Winget might have installed it but not updated this session's PATH.
    if not shutil.which("ffmpeg"):
        local_app_data = os.environ.get('LOCALAPPDATA', '')
        winget_ffmpeg_dir = os.path.join(local_app_data, 'Microsoft', 'WinGet', 'Packages')
        found = False
        if os.path.exists(winget_ffmpeg_dir):
            for root, dirs, files in os.walk(winget_ffmpeg_dir):
                if 'ffmpeg.exe' in files:
                    os.environ['PATH'] += os.pathsep + root
                    found = True
                    break
        if not found:
            print("WARNING: ffmpeg not found on PATH. If this fails, restart your terminal.")

ensure_dependencies()

# 3. Queries for CCTV-style footage
queries = [
    "parking garage entrance CCTV footage",
    "underground parking barrier camera",
    "car park entry exit footage",
    "parking lot surveillance camera sample",
    "traffic camera fixed angle sample footage"
]

def search_and_download():
    # 2. Setup directories
    os.makedirs('dataset/raw_clips', exist_ok=True)
    os.makedirs('dataset/trimmed_clips', exist_ok=True)

    csv_path = 'dataset/sources.csv'
    file_exists = os.path.exists(csv_path)

    with open(csv_path, mode='a', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['filename', 'title', 'channel', 'url']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        
        total_downloaded = 0
        target = 8

        for query in queries:
            if total_downloaded >= target:
                break
                
            print(f"\n--- Searching for: {query} ---")
            
            # 3. Search YouTube
            cmd = [sys.executable, '-m', 'yt_dlp', f'ytsearch3:{query}', '--dump-json']
            try:
                result = subprocess.run(cmd, capture_output=True, text=True)
                lines = result.stdout.strip().split('\n')
                
                for line in lines:
                    if total_downloaded >= target:
                        break
                    if not line.strip():
                        continue
                        
                    try:
                        info = json.loads(line)
                    except:
                        continue
                        
                    url = info.get('webpage_url')
                    title = info.get('title')
                    channel = info.get('uploader')
                    duration = info.get('duration', 0)
                    
                    if duration < 30:
                        print(f"Skipping '{title[:40]}...' (Too short: {duration}s)")
                        continue
                        
                    raw_filename = f"dataset/raw_clips/raw_{total_downloaded}.mp4"
                    trimmed_filename = f"dataset/trimmed_clips/segment_{total_downloaded}.mp4"
                    
                    if os.path.exists(trimmed_filename):
                        print(f"Skipping '{title[:40]}...' (Already downloaded)")
                        total_downloaded += 1
                        continue
                        
                    print(f"\nDownloading '{title}'...")
                    
                    # 4. Download at max 720p mp4
                    dl_cmd = [
                        sys.executable, '-m', 'yt_dlp',
                        '-f', 'bv*[height<=720][ext=mp4]+ba[ext=m4a]/b[height<=720][ext=mp4]/b',
                        '--merge-output-format', 'mp4',
                        '-o', raw_filename,
                        url
                    ]
                    
                    dl_result = subprocess.run(dl_cmd)
                    if dl_result.returncode != 0 or not os.path.exists(raw_filename):
                        print(f"Failed to download '{title}'")
                        continue
                        
                    print(f"Trimming '{title}'...")
                    
                    # 4. Trim 60 seconds starting at 10s, strip audio
                    trim_cmd = [
                        'ffmpeg',
                        '-y',
                        '-ss', '00:00:10',
                        '-i', raw_filename,
                        '-t', '00:01:00',
                        '-an',
                        '-c:v', 'copy',
                        trimmed_filename
                    ]
                    
                    # Use shell=True with string for ffmpeg if we added it to PATH in this python process
                    trim_result = subprocess.run(" ".join(trim_cmd), capture_output=True, shell=True)
                    if trim_result.returncode != 0 or not os.path.exists(trimmed_filename):
                        print(f"Failed to trim '{title}'.")
                        continue
                        
                    # 4. Log source
                    writer.writerow({
                        'filename': f"segment_{total_downloaded}.mp4",
                        'title': title,
                        'channel': channel,
                        'url': url
                    })
                    csvfile.flush() 
                    
                    total_downloaded += 1
                    
            except Exception as e:
                print(f"Error processing query '{query}': {e}")

    # 5. Summary Table
    print("\n--- Summary of Trimmed Clips ---")
    print(f"{'Filename':<20} | {'Resolution':<12} | {'Duration (s)'}")
    print("-" * 55)
    
    if not os.path.exists('dataset/trimmed_clips'):
        print("No clips were trimmed.")
        return
        
    for f in os.listdir('dataset/trimmed_clips'):
        if not f.endswith('.mp4'): continue
        filepath = os.path.join('dataset/trimmed_clips', f)
        
        # Get duration and resolution using ffprobe
        ffprobe_cmd = f"ffprobe -v error -select_streams v:0 -show_entries stream=width,height,duration -of default=noprint_wrappers=1:nokey=1 {filepath}"
        res = subprocess.run(ffprobe_cmd, capture_output=True, text=True, shell=True)
        out = res.stdout.strip().split('\n')
        if len(out) >= 3:
            w, h, d = out[0], out[1], out[2]
            try:
                d = float(d)
                print(f"{f:<20} | {w}x{h:<7} | {d:.1f}s")
            except:
                print(f"{f:<20} | {w}x{h:<7} | Unknown duration")
        else:
             print(f"{f:<20} | Unknown res | Unknown duration")
             
if __name__ == '__main__':
    search_and_download()
