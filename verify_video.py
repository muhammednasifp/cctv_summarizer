
import cv2
import os

def check_video(path):
    print(f"Checking: {path}")
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        print("FAIL: Could not open")
        return
    
    fourcc = int(cap.get(cv2.CAP_PROP_FOURCC))
    codec = "".join([chr((fourcc >> (8 * i)) & 0xFF) for i in range(4)])
    print(f"CODEC: {codec}")
    
    ret, frame = cap.read()
    if ret:
        print("READ: SUCCESS")
    else:
        print("READ: FAIL")
    cap.release()

output_dir = r"a:\Mini\outputs"
for f in os.listdir(output_dir):
    if f.endswith('.mp4'):
        check_video(os.path.join(output_dir, f))
