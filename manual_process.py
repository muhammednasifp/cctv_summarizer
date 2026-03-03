import sys
import os
print(f"Current Path: {sys.path}")
from summarizer.services import VideoSummarizer
import glob

def run_manual():
    upload_dirs = [r"a:\Mini\uploads", r"a:\Mini\media\uploads", r"a:\Mini"]
    output_dir = r"a:\Mini\outputs"
    
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # enhanced pattern matching for various video extensions
    video_extensions = ['*.mp4', '*.mpeg', '*.avi', '*.mov', '*.mkv']
    video_files = []
    
    for upload_dir in upload_dirs:
        if not os.path.exists(upload_dir):
            continue
        for ext in video_extensions:
            video_files.extend(glob.glob(os.path.join(upload_dir, ext)))
        
    if not video_files:
        print(f"No video files found in {upload_dirs}")
        return

    print("Initializing Summarizer...")
    # Ensure model path is absolute to avoid CWD issues
    model_path = os.path.abspath(r"a:\Mini\yolov8n-pose.pt")
    summarizer = VideoSummarizer(model_path=model_path)

    for input_file in video_files:
        filename = os.path.basename(input_file)
        name, ext = os.path.splitext(filename)
        output_file = os.path.join(output_dir, f"summary_{name}.mp4")
        
        print(f"Processing {input_file}...")
        try:
            result = summarizer.summarize(input_file, output_file)
            
            if result:
                print(f"Success! Summarized video saved to: {output_file}")
            else:
                print(f"No important events detected in {filename}.")
        except Exception as e:
            print(f"Error processing {filename}: {e}")

if __name__ == "__main__":
    run_manual()
