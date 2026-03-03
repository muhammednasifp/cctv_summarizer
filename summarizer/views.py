import os
import uuid
import shutil
import threading
from django.shortcuts import render
from django.http import JsonResponse, FileResponse, Http404
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from .services import VideoSummarizer

# We'll use an absolute path to ensure it's found regardless of where the server is started.
model_path = os.path.join(settings.BASE_DIR, 'yolov8n-pose.pt')
summarizer = VideoSummarizer(model_path=model_path)

# In-memory task store
tasks = {}

def index(request):
    return render(request, 'summarizer/index.html')

def process_video_task(task_id, input_path, output_path):
    try:
        tasks[task_id]["status"] = "processing"
        # summarizer.summarize is synchronous and blocking
        result = summarizer.summarize(input_path, output_path)
        
        if result:
            tasks[task_id]["status"] = "completed"
            tasks[task_id]["output_file"] = os.path.basename(output_path)
        else:
            tasks[task_id]["status"] = "no_events"
            
    except Exception as e:
        print(f"Error processing video {task_id}: {e}")
        tasks[task_id]["status"] = "failed"
        tasks[task_id]["error"] = str(e)

@csrf_exempt
def upload_video(request):
    if request.method == 'POST' and request.FILES.get('file'):
        file = request.FILES['file']
        task_id = str(uuid.uuid4())
        
        # Ensure directories exist
        upload_dir = os.path.join(settings.MEDIA_ROOT, 'uploads')
        output_dir = os.path.join(settings.MEDIA_ROOT, 'outputs')
        os.makedirs(upload_dir, exist_ok=True)
        os.makedirs(output_dir, exist_ok=True)
        
        input_filename = f"{task_id}_{file.name}"
        input_path = os.path.join(upload_dir, input_filename)
        # Using output filename format consistent with backend/main.py logic, but ensuring unique path
        output_filename = f"summary_{task_id}.mp4" 
        output_path = os.path.join(output_dir, output_filename)
        
        with open(input_path, 'wb+') as destination:
            for chunk in file.chunks():
                destination.write(chunk)
        
        tasks[task_id] = {
            "status": "queued",
            "original_filename": file.name,
            "progress": 0
        }
        
        # Start background processing
        thread = threading.Thread(target=process_video_task, args=(task_id, input_path, output_path))
        thread.daemon = True
        thread.start()
        
        return JsonResponse({"task_id": task_id})
    return JsonResponse({"error": "Invalid request"}, status=400)

def get_status(request, task_id):
    if task_id not in tasks:
        return JsonResponse({"detail": "Task not found"}, status=404)
    return JsonResponse(tasks[task_id])

def download_file(request, filename):
    output_dir = os.path.join(settings.MEDIA_ROOT, 'outputs')
    path = os.path.join(output_dir, filename)
    if os.path.exists(path):
        return FileResponse(open(path, 'rb'))
    raise Http404("File not found")
