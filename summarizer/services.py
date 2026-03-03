import cv2
import os
import time
import numpy as np
from ultralytics import YOLO
from moviepy import VideoFileClip, concatenate_videoclips

class VideoSummarizer:
    def __init__(self, model_path='yolov8n-pose.pt'):
        print(f"Loading AI Engine: {model_path} (Pose Estimation)")
        self.model = YOLO(model_path)
        # We target specific classes if needed, but for Pose, class 0 is usually 'person'
        # which is what we care about for skeletons.

    def summarize(self, input_path, output_path, segment_duration=2, movement_threshold=5.0):
        """
        Summarizes video using Pose Estimation and Velocity Heuristics.
        - segment_duration: chunk size in seconds
        - movement_threshold: minimum pixel movement per frame to be considered 'suspiciously fast'
        """
        if not os.path.exists(input_path):
            raise FileNotFoundError(f"Input video not found: {input_path}")

        cap = cv2.VideoCapture(input_path)
        if not cap.isOpened():
            raise ValueError(f"Could not open video file: {input_path}")

        fps = cap.get(cv2.CAP_PROP_FPS)
        if fps <= 0:
            cap.release()
            raise ValueError(f"Invalid video FPS: {fps}. File might be corrupted.")

        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = total_frames / fps

        print(f"Processing: {os.path.basename(input_path)} ({duration:.1f}s, {fps} FPS, Pose Enabled)")

        frames_per_segment = int(segment_duration * fps)
        important_segments = []
        
        
        current_frame_idx = 0
        
        # Track previous centers of people to calculate velocity
        prev_centers = [] 

        while True:
            start_time = current_frame_idx / fps
            if start_time >= duration: break
            end_time = min(start_time + segment_duration, duration)

            # Analyze the segment 
            # Strategy: We check every Nth frame to save time, but for accuracy we want speed.
            # Let's check the FIRST frame of the segment for simple detection, 
            # BUT to detect ACTION (velocity), we need to compare at least two frames.
            
            segment_suspicious = False
            reason = ""
            
            # Read first frame of segment
            ret, frame1 = cap.read()
            if not ret: break
            current_frame_idx += 1
            
            # Skip a few frames to get noticeable movement (e.g., 0.2s later)
            skip_frames = int(fps * 0.2) 
            # Ensure we don't skip out of segment
            skip_frames = min(skip_frames, frames_per_segment - 1)
            
            for _ in range(skip_frames):
                ret, _ = cap.read()
                current_frame_idx += 1
            
            # Read second frame
            ret, frame2 = cap.read()
            if not ret: 
                # If we ran out of video, just analyze frame 1
                frame2 = frame1
            else:
                current_frame_idx += 1

            # --- AI INFERENCE (YOLOv8-Pose) ---
            # We run inference on frame2 to see current state
            results = self.model(frame2, verbose=False)[0]
            
            # 1. Crowd Detection
            person_indices = [i for i, c in enumerate(results.boxes.cls) if int(c) == 0]
            if len(person_indices) >= 3:
                segment_suspicious = True
                reason = f"Crowd detected ({len(person_indices)} people)"

            # 2. Velocity / Action Detection
            if not segment_suspicious and len(person_indices) > 0:
                # Get boxes from frame 1 (we need to run inference on it quickly)
                res1 = self.model(frame1, verbose=False)[0]
                boxes1 = res1.boxes.xywh.cpu().numpy() # x_center, y_center, w, h
                
                boxes2 = results.boxes.xywh.cpu().numpy()
                
                if len(boxes1) > 0 and len(boxes2) > 0:
                    # Simple heuristic: magnitude of motion of the "main" actor (largest box)
                    # Use class 0 only
                    p_boxes1 = [b for i, b in enumerate(boxes1) if int(res1.boxes.cls[i]) == 0]
                    p_boxes2 = [b for i, b in enumerate(boxes2) if int(results.boxes.cls[i]) == 0]
                    
                    if p_boxes1 and p_boxes2:
                        # Compare largest person
                        c1 = max(p_boxes1, key=lambda x: x[2]*x[3]) # Width * Height
                        c2 = max(p_boxes2, key=lambda x: x[2]*x[3])
                        
                        dist = np.linalg.norm(c1[:2] - c2[:2])
                        velocity = dist / (skip_frames + 1) # pixels per frame approx
                        
                        if velocity > movement_threshold:
                            segment_suspicious = True
                            reason = f"High Velocity Action ({velocity:.1f} px/f)"

            # Visualization: Always draw skeletons on the frame we might "keep"
            # results.plot() returns the frame with overlay
            # annotated_frame = results.plot()
            # out_writer.write(annotated_frame) # We might not want to write ALL frames, logic below...
            
            if segment_suspicious:
                 print(f" -> [{start_time:.1f}s] {reason}")
                 important_segments.append((start_time, end_time))

            # Skip remaining frames in segment to keep speed up
            remaining = frames_per_segment - (skip_frames + 2)
            for _ in range(max(0, remaining)):
                cap.read()
                current_frame_idx += 1

        cap.release()
        
        # Clean up temp file (we used it just for testing logic, ideally we stream properly)
        # if os.path.exists(temp_output):
        #    os.remove(temp_output)

        if not important_segments:
            print("No significant events detected.")
            return None

        # Merge segments
        merged_segments = []
        if important_segments:
            curr_start, curr_end = important_segments[0]
            for i in range(1, len(important_segments)):
                next_start, next_end = important_segments[i]
                if next_start <= curr_end + 1.0: # 1 second buffer merge
                    curr_end = next_end
                else:
                    merged_segments.append((curr_start, curr_end))
                    curr_start, curr_end = next_start, next_end
            merged_segments.append((curr_start, curr_end))

        print(f"Summarizing into {len(merged_segments)} events...")

        # Re-process video to generate FINAL output with overlays ONLY for suspicious parts
        # This time we run frame-by-frame on suspicious segments to start drawing
        # It's slower but "High Tech" needs the drawing.
        
        final_clips = []
        cap = cv2.VideoCapture(input_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        # Create a writer for the final output
        # Using cv2.VideoWriter and then converting with moviepy for audio is complex.
        # Let's simpler: Use moviepy for cutting, but we can't easily overlay YOLO without processing every frame.
        # Compromise: Generate a new video file using CV2 with overlays, then add audio if needed.
        # For this 'Mini Project', visual overlay is priority. Audio is secondary.
        
        temp_output = output_path.replace(".mp4", "_temp.mp4")
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(temp_output, fourcc, fps, (width, height))
        
        current_frame = 0
        for start, end in merged_segments:
            start_f = int(start * fps)
            end_f = int(end * fps)
            
            cap.set(cv2.CAP_PROP_POS_FRAMES, start_f)
            current_frame = start_f
            
            while current_frame < end_f:
                ret, frame = cap.read()
                if not ret: break
                
                # Inference for visualization
                res = self.model(frame, verbose=False)[0]
                annotated = res.plot()
                
                out.write(annotated)
                current_frame += 1
                
                if current_frame % 50 == 0:
                    print(f" -> Rendering frame {current_frame}/{end_f}...")
                
        cap.release()
        out.release()
        
        # --- RE-ENCODE TO H.264 FOR BROWSER COMPATIBILITY ---
        print(f"Re-encoding to H.264 using moviepy...")
        try:
            from moviepy import VideoFileClip
            clip = VideoFileClip(temp_output)
            # Synchronous write with libx264
            clip.write_videofile(output_path, codec="libx264", audio=False, logger=None)
            clip.close()
            
            # Clean up temp file
            if os.path.exists(temp_output):
                os.remove(temp_output)
            print(f"Summary successfully re-encoded: {output_path}")
        except Exception as e:
            print(f"Re-encoding failed: {e}. Falling back to standard MP4.")
            # If moviepy fails, rename temp to final output path
            if os.path.exists(temp_output):
                if os.path.exists(output_path):
                    os.remove(output_path)
                os.rename(temp_output, output_path)

        return output_path
