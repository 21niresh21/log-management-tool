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

router = APIRouter()

class SettingsUpdate(BaseModel):
    settings: Dict[str, str]

class BuildRequest(BaseModel):
    module_path: str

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
        request.device_id, artifacts, request.remote_path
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

# Pydantic models for request validation
class DeviceCreate(BaseModel):
    name: str
    ip_address: str
    username: str
    password: str
    log_location: str

class DeviceUpdate(BaseModel):
    name: Optional[str] = None
    ip_address: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    log_location: Optional[str] = None

class ConnectionTest(BaseModel):
    ip_address: str
    username: str
    password: str

# Device endpoints
@router.get("/devices")
def get_devices():
    """Get all devices"""
    return db.get_all_devices()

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
        log_location=device.log_location.strip()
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
        log_location=device.log_location.strip() if device.log_location else None
    )
    
    if not updated_device:
        raise HTTPException(status_code=404, detail="Device not found")
    return updated_device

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

@router.post("/devices/{device_id}/download-log")
def download_log(device_id: int):
    """Download log from a device"""
    # Get device details
    device = db.get_device_by_id(device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    # Create downloads directory
    downloads_dir = os.path.join(db.get_base_path(), "downloads")
    
    # Download the log
    success, message, local_file_path = SSHService.download_log(
        ip_address=device['ip_address'],
        username=device['username'],
        password=device['password'],
        log_location=device['log_location'],
        download_dir=downloads_dir
    )
    
    if not success:
        raise HTTPException(status_code=500, detail=message)
    
    # Return the file
    if local_file_path and os.path.exists(local_file_path):
        filename = os.path.basename(local_file_path)
        return FileResponse(
            path=local_file_path,
            filename=filename,
            media_type='application/octet-stream'
        )
    else:
        raise HTTPException(status_code=500, detail="Failed to download log file")
