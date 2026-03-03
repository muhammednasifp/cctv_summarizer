import requests
import time
import os
import sys

BASE_URL = "http://127.0.0.1:8000"
TEST_VIDEO = "summary_874d34fc-5645-4947-8298-fedf621cb568_fight_0831TEMP_MPY_wvf_snd.mp4"

def test_integration():
    print(f"Checking server at {BASE_URL}...")
    try:
        r = requests.get(BASE_URL)
        if r.status_code == 200:
            print("[\u2713] Server is reachable (Home page loaded).")
        else:
            print(f"[\u2717] Server returned {r.status_code} for home page.")
            sys.exit(1)
    except requests.exceptions.ConnectionError:
        print("[\u2717] Failed to connect to server. Is it running?")
        sys.exit(1)

    if not os.path.exists(TEST_VIDEO):
        print(f"[\u26A0] Test video '{TEST_VIDEO}' not found. Skipping full functional test.")
        return

    print(f"Uploading '{TEST_VIDEO}'...")
    try:
        with open(TEST_VIDEO, 'rb') as f:
            files = {'file': f}
            r = requests.post(f"{BASE_URL}/upload", files=files)
            if r.status_code == 200:
                data = r.json()
                task_id = data.get('task_id')
                print(f"[\u2713] Upload successful. Task ID: {task_id}")
            else:
                print(f"[\u2717] Upload failed: {r.text}")
                sys.exit(1)
    except Exception as e:
        print(f"[\u2717] Error during upload: {e}")
        sys.exit(1)

    print("Polling for status...")
    start_time = time.time()
    while True:
        r = requests.get(f"{BASE_URL}/status/{task_id}")
        if r.status_code != 200:
            print(f"[\u2717] Status check failed: {r.text}")
            break
        
        status = r.json()
        state = status.get('status')
        print(f" - Status: {state}")
        
        if state == 'completed':
            print("[\u2713] Processing completed successfully!")
            output_file = status.get('output_file')
            print(f" - Output file: {output_file}")
            
            # Verify download link
            r = requests.head(f"{BASE_URL}/download/{output_file}")
            if r.status_code == 200:
                 print("[\u2713] Download link is valid.")
            else:
                 print(f"[\u2717] Download link invalid: {r.status_code}")
            break
        
        if state == 'failed':
            print(f"[\u2717] Processing failed: {status.get('error')}")
            break
            
        if state == 'no_events':
            print("[\u2713] Processing complete: No suspicious events detected.")
            break

            
        if time.time() - start_time > 60:
            print("[\u2717] Timeout waiting for processing.")
            break
            
        time.sleep(2)

if __name__ == "__main__":
    test_integration()
