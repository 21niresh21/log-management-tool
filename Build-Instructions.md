# How to Build the Executable

This project can be bundled into a standalone Windows executable (`.exe`) that includes both the React/Next.js frontend and the Python/FastAPI backend.

## Prerequisites

1.  **Node.js & npm**: Installed on your system.
2.  **Python 3.10+**: Installed on your system.
3.  **Dependencies**: All frontend and backend dependencies must be installed.

## Build Steps

### 1. Build the Frontend
Navigate to the `frontend` directory and run:
```bash
cd frontend
npm install
# Clean previous builds to reduce size
rm -rf out
npm run build
```
This will create a static export in the `frontend/out` directory.

### 2. Build the Executable
Navigate to the `backend` directory and run:
```bash
cd backend
# Ensure you are in your virtual environment
.\venv\Scripts\activate
# Install PyInstaller
pip install pyinstaller
# Build the EXE
pyinstaller --clean build.spec
```

### 3. Locate the Executable
The final executable will be located in:
`backend/dist/FleetPilot.exe`

## How it Works
- The app uses **PyWebView** to create a native window.
- A **FastAPI** server runs in the background to serve the API and the static frontend files.
- **PyInstaller** bundles the Python interpreter, dependencies, and the `frontend/out` folder into a single file.
- The database is stored in `%USERPROFILE%\.fleetpilot\devices.db` to ensure data persists even when the `.exe` is moved or updated.

## Tips for Reducing Size
- Always delete the `frontend/out` directory before running `npm run build` to ensure no old files are included.
- Use `pyinstaller --clean build.spec` to clear PyInstaller's cache.
