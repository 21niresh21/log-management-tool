# backend/main.py
import webview
import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
import threading
import os
import sys
import time
from database.db import init_db, get_base_path
from api.routes import router

# Create FastAPI app
app = FastAPI(title="Pilot")

# CORS middleware (needed for development)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router, prefix="/api")

@app.on_event("startup")
async def startup_event():
    init_db()

# Get frontend path
def get_frontend_path():
    base = get_base_path()
    if getattr(sys, 'frozen', False):
        # In bundled mode
        return os.path.join(base, 'frontend', 'out')
    else:
        # In development
        return os.path.join(os.path.dirname(base), 'frontend', 'out')

frontend_path = get_frontend_path()

# Mount static files (Next.js build output)
if os.path.exists(frontend_path):
    # Serve Next.js static assets
    static_path = os.path.join(frontend_path, '_next')
    if os.path.exists(static_path):
        app.mount("/_next", StaticFiles(directory=static_path), name="next-static")
    
    # Serve all other requests with index.html
    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        file_path = os.path.join(frontend_path, full_path)
        
        # If it's a file and exists, serve it
        if os.path.isfile(file_path):
            return FileResponse(file_path)
        
        # If it's a directory, try index.html
        if os.path.isdir(file_path):
            index_path = os.path.join(file_path, 'index.html')
            if os.path.exists(index_path):
                return FileResponse(index_path)
        
        # For client-side routes, serve root index.html
        index_path = os.path.join(frontend_path, 'index.html')
        if os.path.exists(index_path):
            return FileResponse(index_path)
        
        return {"error": "Not found"}, 404

def start_fastapi():
    """Start FastAPI server in a separate thread"""
    init_db()  # Initialize database
    uvicorn.run(app, host="127.0.0.1", port=33333, log_level="info")

def main():
    # Start FastAPI in background thread
    api_thread = threading.Thread(target=start_fastapi, daemon=True)
    api_thread.start()
    
    # Give the server a moment to start
    time.sleep(1)
    
    # Create PyWebView window
    window = webview.create_window(
        'Pilot',
        'http://127.0.0.1:33333',
        width=1280,
        height=850,
        resizable=True,
        frameless=False,
        easy_drag=True,
    )
    
    # Start the webview
    webview.start(debug=not getattr(sys, 'frozen', False))  # Disable debug in bundled mode

if __name__ == '__main__':
    main()