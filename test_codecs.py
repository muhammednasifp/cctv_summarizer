
import cv2
import numpy as np
import os

def test_codec(codec_str, extension='.mp4'):
    filename = f"test_{codec_str}{extension}"
    try:
        fourcc = cv2.VideoWriter_fourcc(*codec_str)
        out = cv2.VideoWriter(filename, fourcc, 20.0, (640, 480))
        
        if not out.isOpened():
            return f"{codec_str}: FAILED (Could not open writer)"
            
        for _ in range(20):
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(frame, codec_str, (100, 100), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            out.write(frame)
        
        out.release()
        if os.path.exists(filename):
            size = os.path.getsize(filename)
            os.remove(filename)
            if size > 100:
                return f"{codec_str}: SUCCESS (Size: {size})"
            else:
                return f"{codec_str}: EMPTY/SMALL (Size: {size})"
    except Exception as e:
        return f"{codec_str}: ERROR ({e})"
    return f"{codec_str}: UNKNOWN"

if __name__ == "__main__":
    results = []
    codecs = ['mp4v', 'avc1', 'H264', 'X264', 'XVID']
    for c in codecs:
        ext = '.avi' if c == 'XVID' else '.mp4'
        results.append(test_codec(c, ext))
    
    with open('codec_results.txt', 'w') as f:
        f.write('\n'.join(results))
    print("Done. Results in codec_results.txt")
