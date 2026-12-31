# AI-Based Vehicle In/Out Counter

A computer vision pipeline to count vehicles entering and exiting a parking area using YOLOv8 for detection and ByteTrack for multi-object tracking.

## Setup

1. **Create a virtual environment (optional but recommended):**
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Prepare folders:**
   Place your input videos in the `videos/` folder.

## Running

Run the main pipeline:
```bash
python main.py videos/your_video.mp4
```

The annotated video and any logs will be saved to the `outputs/` folder.
