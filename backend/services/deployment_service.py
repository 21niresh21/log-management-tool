# backend/services/deployment_service.py
import os
import time
import shutil
import logging
from datetime import datetime
from typing import List, Dict, Tuple, Optional
from services.ssh_service import SSHService
from database import db

logger = logging.getLogger(__name__)

class DeploymentService:
    """Service for handling JAR deployment to remote devices"""

    @staticmethod
    def get_build_artifacts(project_root: str) -> List[Dict[str, str]]:
        """
        Find all build artifacts (SNAPSHOT.jar) in target directories
        """
        artifacts = []
        if not os.path.exists(project_root):
            return []

        for root, dirs, files in os.walk(project_root):
            if "target" in dirs:
                target_path = os.path.join(root, "target")
                for file in os.listdir(target_path):
                    if file.endswith("SNAPSHOT.jar"):
                        file_path = os.path.join(target_path, file)
                        mtime = os.path.getmtime(file_path)
                        created_at = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")
                        
                        artifacts.append({
                            "name": file,
                            "module": os.path.basename(root),
                            "absolute_path": file_path,
                            "relative_path": os.path.relpath(file_path, project_root),
                            "created_at": created_at
                        })
        
        return artifacts

    @staticmethod
    def backup_and_deploy(
        device_id: int, 
        artifacts: List[Dict[str, str]], 
        remote_path: str
    ) -> Tuple[bool, str]:
        """
        1. Backup remote path to local storage
        2. Deploy artifacts to remote path
        """
        device = db.get_device_by_id(device_id)
        if not device:
            return False, "Device not found"

        # 1. Prepare Local Backup Path
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        base_path = db.get_base_path()
        backup_dir = os.path.join(base_path, "backups", f"device_{device_id}", timestamp)
        os.makedirs(backup_dir, exist_ok=True)
        backup_zip = os.path.join(backup_dir, "previous_state.tar.gz")

        try:
            # 2. Backup remote directory
            logger.info(f"Backing up {remote_path} from {device['ip_address']} to {backup_zip}")
            success, message = SSHService.download_directory(
                device['ip_address'], device['username'], device['password'],
                remote_path, backup_zip
            )
            
            if not success:
                logger.warning(f"Backup failed: {message}. Proceeding anyway...")
            
            # 3. Upload new JARs
            for artifact in artifacts:
                local_jar = artifact['absolute_path']
                filename = os.path.basename(local_jar)
                # Ensure remote_path ends with / or just join carefully
                remote_path_norm = remote_path.rstrip('/')
                destination = f"{remote_path_norm}/{filename}"
                
                logger.info(f"Deploying {filename} to {device['ip_address']}:{destination}")
                success, message = SSHService.upload_file(
                    device['ip_address'], device['username'], device['password'],
                    local_jar, destination
                )
                
                if not success:
                    return False, f"Failed to upload {filename}: {message}"

            return True, "Backup and Deployment Successful"

        except Exception as e:
            logger.error(f"Deployment failed: {str(e)}")
            return False, f"Deployment Error: {str(e)}"

    @staticmethod
    def restart_device(device_id: int, command: str = "reboot") -> Tuple[bool, str]:
        """Execute restart command on device"""
        device = db.get_device_by_id(device_id)
        if not device:
            return False, "Device not found"
        
        logger.info(f"Sending restart command '{command}' to {device['ip_address']}")
        success, message = SSHService.execute_command(
            device['ip_address'], device['username'], device['password'], command
        )
        return success, message
