# backend/api/routes.py
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from typing import Dict, Optional, List
from pydantic import BaseModel
import os
from database import db
from services.ssh_service import SSHService
from services.maven_service import MavenService
from services.deployment_service import DeploymentService
from services.log_service import LogService
from datetime import datetime

router = APIRouter()

class SettingsUpdate(BaseModel):
    settings: Dict[str, str]

class BuildRequest(BaseModel):
    module_path: str

class OpenLogRequest(BaseModel):
    device: str
    filename: str

class RenameLogRequest(BaseModel):
    device: str
    old_filename: str
    new_filename: str

class CollectRequest(BaseModel):
    artifact_paths: Optional[List[str]] = None

@router.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "ok"}

@router.get("/settings")
def get_settings():
    """Get all application settings"""
    return db.get_all_settings()

@router.patch("/settings")
def update_settings(update: SettingsUpdate):
    """Update application settings"""
    for key, value in update.settings.items():
        db.update_setting(key, value)
    return db.get_all_settings()

@router.get("/deployment/scan")
def scan_modules():
    """Scan root project path for Maven modules"""
    project_path = db.get_setting("project_path")
    if not project_path or not os.path.exists(project_path):
        raise HTTPException(status_code=400, detail="Invalid project path. Please configure it in settings.")
    
    modules = MavenService.discover_modules(project_path)
    return modules

class BuildRequest(BaseModel):
    module_path: str

@router.get("/deployment/java-version")
def get_java_version():
    """Get Java version from configured path or system default"""
    java_home = db.get_setting("java_home")
    return {"version": MavenService.get_java_version(java_home)}

@router.post("/deployment/build")
def build_module(request: BuildRequest):
    """Build a single Maven module"""
    settings_xml = db.get_setting("settings_xml_path")
    java_home = db.get_setting("java_home")
    success, message, command = MavenService.run_build(request.module_path, settings_xml, java_home)
    
    return {
        "success": success,
        "message": message,
        "command": command
    }

class DeployRequest(BaseModel):
    device_id: int
    artifact_paths: List[str]
    remote_path: str
    backup_path: Optional[str] = None

class RestartRequest(BaseModel):
    device_id: int
    command: Optional[str] = "sudo reboot"

@router.get("/deployment/artifacts")
def get_artifacts():
    """Scan for built JAR artifacts"""
    project_path = db.get_setting("project_path")
    if not project_path:
        raise HTTPException(status_code=400, detail="Project path not configured")
    return DeploymentService.get_build_artifacts(project_path)

@router.post("/deployment/deploy")
def deploy_artifacts(request: DeployRequest):
    """Deploy artifacts to a remote device"""
    # Convert paths to artifact objects
    artifacts = [{"absolute_path": p} for p in request.artifact_paths]
    success, message = DeploymentService.backup_and_deploy(
        request.device_id, artifacts, request.remote_path, request.backup_path
    )
    if not success:
        raise HTTPException(status_code=500, detail=message)
    return {"message": message}

@router.post("/deployment/restart")
def restart_device(request: RestartRequest):
    """Restart a remote device"""
    success, message = DeploymentService.restart_device(request.device_id, request.command)
    if not success:
        raise HTTPException(status_code=500, detail=message)
    return {"message": message}

@router.post("/deployment/collect")
def collect_jars_action(request: CollectRequest):
    """Collect specific or all built JARs to the configured collection path"""
    project_path = db.get_setting("project_path")
    collection_path = db.get_setting("jar_collection_path")
    
    if not project_path:
        raise HTTPException(status_code=400, detail="Project path not configured")
    if not collection_path:
        raise HTTPException(status_code=400, detail="Jar collection path not configured in settings")
        
    success, message, files = DeploymentService.collect_jars(
        project_path, collection_path, request.artifact_paths
    )
    if not success:
        raise HTTPException(status_code=500, detail=message)
        
    return {
        "message": message,
        "files_collected": files
    }

# Log Filter Config Model
class LogFilterConfig(BaseModel):
    selected_modules: List[str] = []
    custom_keywords: List[str] = []
    included_levels: List[str] = ["INFO", "ERROR", "FATAL", "WARN"]
    always_keep_errors: bool = True
    package_depth: int = 0

# Pydantic models for request validation
class DeviceCreate(BaseModel):
    name: str
    ip_address: str
    username: str
    password: str
    log_location: str
    filter_config: Optional[str] = None

class DeviceUpdate(BaseModel):
    name: Optional[str] = None
    ip_address: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    log_location: Optional[str] = None
    filter_config: Optional[str] = None
    smart_filter_enabled: Optional[int] = None

class ConnectionTest(BaseModel):
    ip_address: str
    username: str
    password: str

# Device endpoints
@router.get("/devices")
def get_devices():
    """Get all devices"""
    devices = db.get_all_devices()
    import logging
    logging.getLogger("uvicorn").info(f"Retrieved devices from DB: {[dict(d) for d in devices]}")
    return devices

@router.get("/devices/{device_id}")
def get_device(device_id: int):
    """Get a specific device by ID"""
    device = db.get_device_by_id(device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    return device

@router.post("/devices", status_code=201)
def create_device(device: DeviceCreate):
    """Create a new device"""
    # Validate input
    if not device.name.strip():
        raise HTTPException(status_code=400, detail="Device name is required")
    if not device.ip_address.strip():
        raise HTTPException(status_code=400, detail="IP address is required")
    if not device.username.strip():
        raise HTTPException(status_code=400, detail="Username is required")
    if not device.password.strip():
        raise HTTPException(status_code=400, detail="Password is required")
    if not device.log_location.strip():
        raise HTTPException(status_code=400, detail="Log location is required")
    
    # Create device
    new_device = db.create_device(
        name=device.name.strip(),
        ip_address=device.ip_address.strip(),
        username=device.username.strip(),
        password=device.password.strip(),
        log_location=device.log_location.strip(),
        filter_config=device.filter_config
    )
    return new_device

@router.put("/devices/{device_id}")
def update_device(device_id: int, device: DeviceUpdate):
    """Update a device's information"""
    updated_device = db.update_device(
        device_id,
        name=device.name.strip() if device.name else None,
        ip_address=device.ip_address.strip() if device.ip_address else None,
        username=device.username.strip() if device.username else None,
        password=device.password.strip() if device.password else None,
        log_location=device.log_location.strip() if device.log_location else None,
        filter_config=device.filter_config,
        smart_filter_enabled=device.smart_filter_enabled
    )
    
    if not updated_device:
        raise HTTPException(status_code=404, detail="Device not found")
    return updated_device

@router.post("/devices/{device_id}/filter-config")
def update_device_filter_config(device_id: int, config: LogFilterConfig):
    """Update only the filter configuration for a device"""
    import json
    updated_device = db.update_device(
        device_id,
        filter_config=config.json()
    )
    if not updated_device:
        raise HTTPException(status_code=404, detail="Device not found")
    return {"status": "success"}

@router.get("/logs/{filename:path}/scan-modules")
def scan_log_modules(filename: str, device: str):
    """Scan a local log file for unique modules"""
    logs_root = db.get_setting("logs_storage_path")
    if not logs_root:
        logs_root = os.path.join(db.get_persistent_path(), "logs")
    
    file_path = os.path.join(logs_root, device, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Log file not found")
    
    modules = LogService.scan_modules(file_path)
    return {"modules": modules}

@router.post("/logs/{filename:path}/filter")
def filter_log_manual(filename: str, device: str, config: LogFilterConfig):
    """Manually apply filtering to an existing log file"""
    logs_root = db.get_setting("logs_storage_path")
    if not logs_root:
        logs_root = os.path.join(db.get_persistent_path(), "logs")
    
    file_path = os.path.join(logs_root, device, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Log file not found")
    
    success, message = LogService.filter_log(file_path, config.dict())
    if not success:
        raise HTTPException(status_code=500, detail=message)
    return {"message": message}

@router.delete("/devices/{device_id}")
def delete_device(device_id: int):
    """Delete a device"""
    if not db.delete_device(device_id):
        raise HTTPException(status_code=404, detail="Device not found")
    return {"message": "Device deleted successfully"}

@router.post("/devices/test-connection")
def test_connection(connection: ConnectionTest):
    """Test SSH connection to a device"""
    success, message = SSHService.test_connection(
        ip_address=connection.ip_address,
        username=connection.username,
        password=connection.password
    )
    
    return {
        "success": success,
        "message": message
    }

@router.post("/devices/{device_id}/clear-log")
def clear_device_log(device_id: int):
    """Clear the remote log file on a device"""
    success, message = DeploymentService.clear_remote_log(device_id)
    if not success:
        raise HTTPException(status_code=500, detail=message)
    return {"message": message}

@router.post("/logs/sync-local")
def sync_local_logs():
    """Scan the local logs directory and update the database index"""
    # Get log storage path
    logs_root = db.get_setting("logs_storage_path")
    if not logs_root:
        logs_root = os.path.join(db.get_persistent_path(), "logs")
    
    if not os.path.exists(logs_root):
        os.makedirs(logs_root, exist_ok=True)
        return {"message": "Logs directory created. No logs found to sync."}

    devices = db.get_all_devices()
    device_map = {d['name'].replace(" ", "_").lower(): d['id'] for d in devices}
    
    new_files = 0
    # Scan device subdirectories
    for device_folder in os.listdir(logs_root):
        device_path = os.path.join(logs_root, device_folder)
        if os.path.isdir(device_path) and device_folder.lower() in device_map:
            device_id = device_map[device_folder.lower()]
            for filename in os.listdir(device_path):
                if filename.endswith('.log'):
                    # We don't need to do anything complex, just ensure it's in DB if we were using a DB-backed file list
                    # For now, our LogService.get_local_logs already scans the filesystem directly
                    new_files += 1
    
    return {"message": f"Scan complete. Found {new_files} files across {len(device_map)} devices."}

@router.post("/devices/{device_id}/download-log")
def fetch_remote_log(device_id: int):
    """Explicitly download a log from a remote device via SSH"""
    # ... rest of the SSH logic ...
    # Get device details
    device = db.get_device_by_id(device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    # Get log storage path
    logs_root = db.get_setting("logs_storage_path")
    if not logs_root:
        logs_root = os.path.join(db.get_persistent_path(), "logs")
    
    # Create device-specific logs directory
    device_logs_dir = os.path.join(logs_root, device['name'].replace(" ", "_"))
    os.makedirs(device_logs_dir, exist_ok=True)
    
    # Download to temporary location within the logs root to respect custom storage selection
    temp_dir = os.path.join(logs_root, ".temp_downloads")
    os.makedirs(temp_dir, exist_ok=True)
    
    success, message, local_file_path = SSHService.download_log(
        ip_address=device['ip_address'],
        username=device['username'],
        password=device['password'],
        log_location=device['log_location'],
        download_dir=temp_dir
    )
    
    if not success:
        raise HTTPException(status_code=500, detail=message)
    
    if local_file_path and os.path.exists(local_file_path):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        original_filename = os.path.basename(local_file_path)
        new_filename = f"{timestamp}_{original_filename}"
        permanent_path = os.path.join(device_logs_dir, new_filename)
        
        import shutil
        shutil.move(local_file_path, permanent_path)
        
        # Apply filtering if enabled and config exists
        filter_status = "Smart Filter Disabled (Full Log)"
        scanned_modules = []
        
        if device.get('smart_filter_enabled', 1) and device['filter_config']:
            try:
                import json
                config = json.loads(device['filter_config'])
                f_success, f_message = LogService.filter_log(permanent_path, config)
                filter_status = f_message if f_success else f"Filter failed: {f_message}"
            except Exception as e:
                filter_status = f"Error parsing filter config: {str(e)}"
        else:
            # First run: Scan modules to help user configure filters
            try:
                scanned_modules = LogService.scan_modules(permanent_path)
            except:
                pass # Non-critical if scan fails
        
        return {
            "message": "Log downloaded successfully",
            "filename": new_filename,
            "device": device['name'],
            "filter_status": filter_status,
            "scanned_modules": scanned_modules
        }
    else:
        raise HTTPException(status_code=500, detail="Failed to download log file")

@router.get("/logs")
def get_all_logs():
    """Get all local logs"""
    logs_root = db.get_setting("logs_storage_path")
    if not logs_root:
        logs_root = os.path.join(db.get_persistent_path(), "logs")
    return LogService.get_local_logs(logs_root)

@router.get("/logs/download/{device}/{filename}")
def download_local_log(device: str, filename: str):
    """Download a previously synced log file"""
    logs_root = db.get_setting("logs_storage_path")
    if not logs_root:
        logs_root = os.path.join(db.get_persistent_path(), "logs")
    
    file_path = os.path.join(logs_root, device, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Log file not found")
    
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type='text/plain'
    )

@router.post("/logs/open")
def open_log_in_editor(request: OpenLogRequest):
    """Open a log file in the configured editor or notepad"""
    logs_root = db.get_setting("logs_storage_path")
    if not logs_root:
        logs_root = os.path.join(db.get_persistent_path(), "logs")
    
    file_path = os.path.join(logs_root, request.device, request.filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Log file not found")
    
    editor_path = db.get_setting("editor_path", "notepad.exe")
    
    try:
        import subprocess
        # Use Popen so it doesn't block the API thread
        subprocess.Popen([editor_path, file_path])
        return {"message": f"Opening {request.filename} in {os.path.basename(editor_path)}"}
    except Exception as e:
        # Fallback to notepad if custom editor fails
        if editor_path != "notepad.exe":
            try:
                subprocess.Popen(["notepad.exe", file_path])
                return {"message": "Custom editor failed. Opened with notepad.exe instead.", "error": str(e)}
            except:
                pass
        raise HTTPException(status_code=500, detail=f"Failed to open editor: {str(e)}")

@router.post("/logs/rename")
def rename_log_file(request: RenameLogRequest):
    """Rename a local log file"""
    logs_root = db.get_setting("logs_storage_path")
    if not logs_root:
        logs_root = os.path.join(db.get_persistent_path(), "logs")
    
    device_dir = os.path.join(logs_root, request.device)
    
    # Validation: Ensure they both end with .log
    if not request.old_filename.endswith('.log') or not request.new_filename.endswith('.log'):
         raise HTTPException(status_code=400, detail="Filename must end with .log")

    success, message = LogService.rename_log(device_dir, request.old_filename, request.new_filename)
    if not success:
        raise HTTPException(status_code=400, detail=message)
    
    return {"message": message}
