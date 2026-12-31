import os
import glob
import zipfile
import yaml
from ultralytics import YOLO

def setup_dataset():
    # 1. Automatically find the Roboflow zip file in your Downloads folder
    user_home = os.path.expanduser('~')
    downloads_dir = os.path.join(user_home, 'Downloads')
    
    zip_path = None
    for z in glob.glob(os.path.join(downloads_dir, '*VEHICLE*COUNTER*.zip')):
        zip_path = z
        break
        
    if not zip_path:
        print("Could not find the Roboflow zip in your Downloads folder.")
        return False

    dataset_dir = os.path.abspath('dataset/custom_training_data')
    os.makedirs(dataset_dir, exist_ok=True)
    
    # 2. Extract the dataset
    print(f"Extracting {os.path.basename(zip_path)} into {dataset_dir}...")
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extractall(dataset_dir)
        
    # 3. Fix data.yaml paths
    # Roboflow sometimes writes incorrect paths into the data.yaml file, so we dynamically fix them
    yaml_path = os.path.join(dataset_dir, 'data.yaml')
    if os.path.exists(yaml_path):
        with open(yaml_path, 'r') as f:
            data = yaml.safe_load(f)
            
        data['path'] = dataset_dir
        data['train'] = 'train/images'
        
        # Check if Roboflow named the validation folder 'valid' or 'val'
        if os.path.exists(os.path.join(dataset_dir, 'valid', 'images')):
            data['val'] = 'valid/images'
        elif os.path.exists(os.path.join(dataset_dir, 'val', 'images')):
            data['val'] = 'val/images'
            
        if 'test' in data and os.path.exists(os.path.join(dataset_dir, 'test', 'images')):
            data['test'] = 'test/images'
            
        with open(yaml_path, 'w') as f:
            yaml.dump(data, f)
            
        print("Fixed data.yaml configuration.")
        return yaml_path
    else:
        print("Could not find data.yaml in the extracted dataset.")
        return None

def train_model(yaml_path):
    print("\n==================================================")
    print("🚀 Starting Extended YOLOv8 Training 🚀")
    print("==================================================")
    
    # Load the interrupted v2 checkpoint to resume
    checkpoint_weights = 'runs/detect/custom_vehicle_counter_v2/weights/last.pt'
    if os.path.exists(checkpoint_weights):
        print(f"Loading checkpoint from {checkpoint_weights}...")
        model = YOLO(checkpoint_weights)
    else:
        print("Checkpoint not found, something went wrong...")
        return
    
    print(f"Training on your custom dataset: {yaml_path}")
    print("Training for 50 additional epochs! This will take a while. Sit back and relax!\n")
    
    # Train for 50 epochs (resuming from where it left off)
    print("Resuming training from the last saved checkpoint...")
    results = model.train(resume=True)
    
    print("\n==================================================")
    print("🎉 Extended Training Complete! 🎉")
    print("Your new custom model weights have been saved to:")
    print("runs/detect/custom_vehicle_counter_v2/weights/best.pt")
    print("==================================================")

if __name__ == '__main__':
    yaml_config = setup_dataset()
    if yaml_config:
        train_model(yaml_config)
