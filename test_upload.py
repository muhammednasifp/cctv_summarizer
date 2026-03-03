import requests
import time

# Create a dummy video file (just random bytes, not valid video but enough to test transfer)
# 10MB
with open('test_video.mp4', 'wb') as f:
    f.write(b'0' * 10 * 1024 * 1024)

url = 'http://127.0.0.1:8000/upload'
files = {'file': open('test_video.mp4', 'rb')}

print("Sending upload request...")
start = time.time()
try:
    response = requests.post(url, files=files)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
    print(f"Time taken: {time.time() - start:.2f}s")
except Exception as e:
    print(f"Error: {e}")
