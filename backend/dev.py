# backend/dev.py
import uvicorn

if __name__ == '__main__':
    print("🔥 Starting in DEVELOPMENT mode with hot reload")
    print("📱 Open http://localhost:33333 in your browser")
    print("🔄 Changes will auto-reload")
    
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=33333,
        reload=True,
        reload_dirs=[".", "api", "database"],  # Watch these directories
        log_level="info"
    )