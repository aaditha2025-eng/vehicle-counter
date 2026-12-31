# AI-Based Vehicle Parking Counter

A Python computer vision project for detecting, tracking, and counting vehicles crossing configurable entry/exit lines to estimate parking occupancy.

## What's Included
- **`app.py`:** Flask live dashboard supporting video file uploads, configurable parking capacity, MJPEG streaming (`/video_feed`), live stats (`/stats`), and CSV event logging. *(Video file uploads were tested; webcam input remains unverified.)*
- **`main.py`:** YOLOv8 + ByteTrack CLI detection and tracking pipeline.
- **`baseline_main.py`:** Classical OpenCV MOG2 + CentroidTracker baseline pipeline.
- **`counter/`:** Shared detector, tracker, line-counting (double-line buffer with spatial/temporal deduplication), config, and video-streaming modules.
- **Training & data scripts:** `download_dataset.py`, `kaggle_processor.py`, `batch_process.py`, `auto_annotate.py`, `train.py`, and `evaluate.py`.

## Excluded Local Files
Datasets (`dataset/`), video clips (`videos/`, `raw_clips/`, `trimmed_clips/`), model weights (`*.pt`), generated outputs (`outputs/`, `runs/`), CSV files (`*.csv`), virtual environments (`venv/`), and capture media (`portfolio-media/`) are excluded via `.gitignore`.

## Setup and Running

1. **Create a virtual environment and install dependencies:**
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   pip install -r requirements.txt
   ```
2. **Run the Flask web dashboard:**
   ```bash
   python app.py
   ```
3. **Or run a CLI pipeline on a local video placed in `videos/`:**
   ```bash
   python main.py videos/your_video.mp4
   python baseline_main.py videos/your_video.mp4
   ```

## AI-Assisted Development
This project was developed with AI assistance from Google Antigravity and Codex.
