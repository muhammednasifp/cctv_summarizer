
from moviepy import ColorClip
import os

try:
    clip = ColorClip(size=(640, 480), color=(255, 0, 0), duration=1)
    # In moviepy 2.x, write_videofile is still there
    clip.write_videofile("test_moviepy.mp4", fps=24)
    if os.path.exists("test_moviepy.mp4"):
        print("moviepy SUCCESS")
        os.remove("test_moviepy.mp4")
    else:
        print("moviepy FAILED - file not created")
except Exception as e:
    print(f"moviepy ERROR: {e}")
