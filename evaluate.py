import argparse
import csv
import os

# Define how many frames a prediction can be off from ground truth and still be considered a match
TOLERANCE_FRAMES = 30

def load_csv(filepath):
    events = []
    if not os.path.exists(filepath):
        print(f"Error: Could not find {filepath}")
        return events
        
    with open(filepath, mode='r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            events.append({
                'frame': int(row['Frame']),
                'direction': row['Direction'].upper().strip()
            })
    return events

def evaluate(gt_events, pred_events):
    directions = ["ENTRY", "EXIT"]
    
    for direction in directions:
        print(f"\n--- Evaluating {direction} events ---")
        
        gt_dir = [e for e in gt_events if e['direction'] == direction]
        pred_dir = [e for e in pred_events if e['direction'] == direction]
        
        # We will try to match each GT event to a Pred event
        matched_preds = set()
        missed_crossings = 0
        
        for gt in gt_dir:
            best_match_idx = -1
            min_dist = float('inf')
            
            for i, pred in enumerate(pred_dir):
                if i in matched_preds:
                    continue
                
                dist = abs(gt['frame'] - pred['frame'])
                if dist <= TOLERANCE_FRAMES and dist < min_dist:
                    min_dist = dist
                    best_match_idx = i
                    
            if best_match_idx != -1:
                matched_preds.add(best_match_idx)
            else:
                missed_crossings += 1
                
        false_positives = len(pred_dir) - len(matched_preds)
        
        print(f"Ground Truth Count: {len(gt_dir)}")
        print(f"Predicted Count:    {len(pred_dir)}")
        print(f"Total Count Error:  {abs(len(gt_dir) - len(pred_dir))}")
        print(f"Missed Crossings:   {missed_crossings}")
        print(f"False Positives:    {false_positives}")

def main():
    parser = argparse.ArgumentParser(description="Evaluate predicted crossing events against ground truth.")
    parser.add_argument("ground_truth", type=str, help="Path to ground truth CSV file")
    parser.add_argument("--predicted", type=str, default="outputs/crossing_events.csv", help="Path to predicted CSV file")
    
    args = parser.parse_args()
    
    print(f"Loading Ground Truth from {args.ground_truth}...")
    gt_events = load_csv(args.ground_truth)
    
    print(f"Loading Predictions from {args.predicted}...")
    pred_events = load_csv(args.predicted)
    
    if not gt_events and not pred_events:
        print("Both files are empty or missing.")
        return
        
    evaluate(gt_events, pred_events)

if __name__ == '__main__':
    main()
