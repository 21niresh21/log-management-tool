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
        remote_path: str,
        backup_path: Optional[str] = None
    ) -> Tuple[bool, str]:
        """
        1. Backup remote path to local storage (or custom path)
        2. Deploy artifacts to remote path
        """
        device = db.get_device_by_id(device_id)
        if not device:
            return False, "Device not found"

        # 1. Prepare Local Backup Path
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        if backup_path:
            backup_dir = backup_path
            if not os.path.isabs(backup_dir):
                base_path = db.get_base_path()
                backup_dir = os.path.join(base_path, backup_dir)
        else:
            base_path = db.get_base_path()
            backup_dir = os.path.join(base_path, "backups", f"device_{device_id}", timestamp)
        
        os.makedirs(backup_dir, exist_ok=True)
        backup_zip = os.path.join(backup_dir, f"previous_state_{timestamp}.tar.gz")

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

    @staticmethod
    def clear_remote_log(device_id: int) -> Tuple[bool, str]:
        """Clear the content of the remote log file, handlingBoth file and directory paths"""
        device = db.get_device_by_id(device_id)
        if not device:
            return False, "Device not found"
        
        log_path = device.get('log_location', '').strip()
        if not log_path:
            return False, "Log location not configured for this device"
            
        logger.info(f"Clearing remote log {log_path} on {device['ip_address']}")
        
        # Robust one-liner for remote shell
        # 1. Remount common partitions
        # 2. If dir, find and delete only .log files (excluding .log.gz)
        # 3. If file, delete it
        command = (
            "for p in / /systemdata /userdata /data; do mount -o remount,rw $p 2>/dev/null || true; done; "
            f'if [ -d "{log_path}" ]; then '
            f'  find "{log_path}" -maxdepth 1 -type f -name "*.log" ! -name "*.log.gz" -exec rm -f {{}} \\;; '
            f'  echo "Logs cleared in directory: {log_path}"; '
            f'else '
            f'  rm -f "{log_path}" && echo "Log file cleared: {log_path}"; '
            f'fi'
        )
        
        success, message = SSHService.execute_command(
            device['ip_address'], device['username'], device['password'], command
        )
        if success:
            return True, message
        return False, f"Failed to delete log: {message}"

    @staticmethod
    def collect_jars(project_root: str, collection_path: str, artifact_paths: Optional[List[str]] = None) -> Tuple[bool, str, List[str]]:
        """
        Collect built JAR artifacts and copy them to collection_path.
        If artifact_paths is provided, only those are collected. 
        Otherwise, all artifacts found are collected.
        """
        if not os.path.exists(project_root):
            return False, "Project root does not exist", []
        
        if not collection_path:
            return False, "Jar collection path not configured", []

        try:
            if not os.path.exists(collection_path):
                os.makedirs(collection_path, exist_ok=True)
            
            if artifact_paths:
                # Use provided paths
                artifacts_to_collect = [{"absolute_path": p} for p in artifact_paths]
            else:
                # Scan all
                artifacts_to_collect = DeploymentService.get_build_artifacts(project_root)
            
            if not artifacts_to_collect:
                return False, "No artifacts found to collect.", []
            
            collected_files = []
            for artifact in artifacts_to_collect:
                src = artifact['absolute_path']
                if not os.path.exists(src):
                    logger.warning(f"Artifact not found: {src}")
                    continue
                    
                filename = os.path.basename(src)
                dst = os.path.join(collection_path, filename)
                
                logger.info(f"Collecting {filename} to {collection_path}")
                shutil.copy2(src, dst)
                collected_files.append(filename)
            
            return True, f"Successfully collected {len(collected_files)} JARs", collected_files
            
        except Exception as e:
            logger.error(f"Error collecting jars: {str(e)}")
            return False, f"Collection error: {str(e)}", []
