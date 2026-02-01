import subprocess
import time
import sys
import os

def run_backend():
    print("Starting Backend...")
    return subprocess.Popen([sys.executable, "-m", "uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"], cwd=os.getcwd())

def run_frontend():
    print("Starting Frontend...")
    # Using npm run dev (assumes npm install has been run)
    return subprocess.Popen(["npm", "run", "dev"], cwd=os.path.join(os.getcwd(), "webapp"), shell=True)

if __name__ == "__main__":
    try:
        backend = run_backend()
        time.sleep(2)
        frontend = run_frontend()
        
        print("\nLMSCourt is launching!")
        print("Backend: http://localhost:8000")
        print("Frontend: http://localhost:5173")
        print("Press Ctrl+C to stop both servers.")
        
        backend.wait()
        frontend.wait()
    except KeyboardInterrupt:
        print("\nStopping servers...")
        backend.terminate()
        frontend.terminate()
        sys.exit(0)
