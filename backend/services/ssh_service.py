# backend/services/ssh_service.py
import paramiko
import os
import time
from typing import Dict, Tuple, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SSHService:
    """Service for SSH operations on remote devices"""
    
    @staticmethod
    def test_connection(ip_address: str, username: str, password: str, 
                       port: int = 22) -> Tuple[bool, str]:
        """
        Test SSH connection to a device
        
        Args:
            ip_address: IP address of the device
            username: SSH username
            password: SSH password
            port: SSH port (default 22)
            
        Returns:
            Tuple of (success: bool, message: str)
        """
        ssh = None
        try:
            ssh = paramiko.SSHClient()
            ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            
            ssh.connect(
                hostname=ip_address,
                port=port,
                username=username,
                password=password,
                timeout=10
            )
            
            # Test by executing a simple command
            stdin, stdout, stderr = ssh.exec_command('echo "Connection test successful"')
            result = stdout.read().decode().strip()
            
            logger.info(f"Connection test successful for {ip_address}")
            return True, "Connection successful"
            
        except paramiko.AuthenticationException:
            logger.error(f"Authentication failed for {ip_address}")
            return False, "Authentication failed. Please check username and password."
        except paramiko.SSHException as e:
            logger.error(f"SSH error for {ip_address}: {str(e)}")
            return False, f"SSH error: {str(e)}"
        except Exception as e:
            logger.error(f"Connection error for {ip_address}: {str(e)}")
            return False, f"Connection error: {str(e)}"
        finally:
            if ssh:
                ssh.close()
    
    @staticmethod
    def download_log(ip_address: str, username: str, password: str, 
                     log_location: str, download_dir: str, 
                     port: int = 22) -> Tuple[bool, str, Optional[str]]:
        """
        Download log file from remote device
        
        Args:
            ip_address: IP address of the device
            username: SSH username
            password: SSH password
            log_location: Path to log file or directory on remote device
            download_dir: Local directory to save the downloaded file
            port: SSH port (default 22)
            
        Returns:
            Tuple of (success: bool, message: str, local_file_path: Optional[str])
        """
        ssh = None
        sftp = None
        
        try:
            # Create SSH connection
            ssh = paramiko.SSHClient()
            ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            ssh.connect(
                hostname=ip_address,
                port=port,
                username=username,
                password=password,
                timeout=10
            )
            
            sftp = ssh.open_sftp()
            
            # Determine if log_location is a file or directory
            try:
                stat = sftp.stat(log_location)
                # Check if it's a directory
                stdin, stdout, stderr = ssh.exec_command(f'test -d "{log_location}" && echo "dir" || echo "file"')
                is_directory = stdout.read().decode().strip() == "dir"
            except FileNotFoundError:
                return False, f"Log location not found: {log_location}", None
            
            remote_file_path = None
            
            if is_directory:
                # Find .log file (not .log.gz) in directory
                stdin, stdout, stderr = ssh.exec_command(
                    f'find "{log_location}" -maxdepth 1 -type f -name "*.log" ! -name "*.log.gz" | head -n 1'
                )
                remote_file_path = stdout.read().decode().strip()
                
                if not remote_file_path:
                    return False, "No .log file found in the specified directory", None
            else:
                # It's a file, use it directly
                remote_file_path = log_location
            
            # Create local download directory if it doesn't exist
            os.makedirs(download_dir, exist_ok=True)
            
            # Extract filename from remote path
            filename = os.path.basename(remote_file_path)
            local_file_path = os.path.join(download_dir, filename)
            
            # Download the file
            sftp.get(remote_file_path, local_file_path)
            
            logger.info(f"Successfully downloaded log from {ip_address}: {filename}")
            return True, f"Log downloaded successfully: {filename}", local_file_path
            
        except paramiko.AuthenticationException:
            logger.error(f"Authentication failed for {ip_address}")
            return False, "Authentication failed", None
        except paramiko.SSHException as e:
            logger.error(f"SSH error for {ip_address}: {str(e)}")
            return False, f"SSH error: {str(e)}", None
        except Exception as e:
            logger.error(f"Download error for {ip_address}: {str(e)}")
            return False, f"Download error: {str(e)}", None
    @staticmethod
    def upload_file(ip_address: str, username: str, password: str, 
                   local_path: str, remote_path: str, 
                   port: int = 22) -> Tuple[bool, str]:
        """Upload a file to remote device"""
        ssh = None
        sftp = None
        try:
            ssh = paramiko.SSHClient()
            ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            ssh.connect(hostname=ip_address, port=port, username=username, password=password, timeout=15)
            
            sftp = ssh.open_sftp()
            
            # Ensure remote directory exists
            remote_dir = os.path.dirname(remote_path)
            ssh.exec_command(f"mkdir -p \"{remote_dir}\"")
            
            sftp.put(local_path, remote_path)
            logger.info(f"Uploaded {local_path} to {ip_address}:{remote_path}")
            return True, "Upload successful"
        except Exception as e:
            logger.error(f"Upload error: {str(e)}")
            return False, f"Upload error: {str(e)}"
        finally:
            if sftp: sftp.close()
            if ssh: ssh.close()

    @staticmethod
    def download_directory(ip_address: str, username: str, password: str, 
                         remote_dir: str, local_zip_path: str, 
                         port: int = 22) -> Tuple[bool, str]:
        """Backup a remote directory by streaming a tarball to local file without creating remote temp files"""
        ssh = None
        try:
            ssh = paramiko.SSHClient()
            ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            ssh.connect(hostname=ip_address, port=port, username=username, password=password, timeout=15)
            
            # 1. Check if directory exists
            stdin, stdout, stderr = ssh.exec_command(f"test -d \"{remote_dir}\" && echo 'exists'")
            if stdout.read().decode().strip() != 'exists':
                return False, f"Remote directory {remote_dir} does not exist"

            # 2. Stream tarball to stdout (-czf - for stdout)
            parent_dir = os.path.dirname(remote_dir)
            dir_name = os.path.basename(remote_dir)
            command = f"tar -czf - -C \"{parent_dir}\" \"{dir_name}\""
            
            logger.info(f"Streaming backup of {remote_dir} from {ip_address}...")
            stdin, stdout, stderr = ssh.exec_command(command)
            
            # 3. Read from stdout binary stream and write to local file
            with open(local_zip_path, 'wb') as f:
                while True:
                    data = stdout.read(65536) # 64KB chunks
                    if not data:
                        break
                    f.write(data)
            
            # Check for errors in stderr
            err = stderr.read().decode().strip()
            if err and "tar: Removing leading" not in err:
                logger.warning(f"Tar warning/error: {err}")
                
            return True, "Backup successful"
        except Exception as e:
            logger.error(f"Backup error: {str(e)}")
            return False, f"Backup error: {str(e)}"
        finally:
            if ssh: ssh.close()

    @staticmethod
    def execute_command(ip_address: str, username: str, password: str, 
                        command: str, port: int = 22) -> Tuple[bool, str]:
        """Execute a general SSH command"""
        ssh = None
        try:
            ssh = paramiko.SSHClient()
            ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            ssh.connect(hostname=ip_address, port=port, username=username, password=password, timeout=15)
            
            stdin, stdout, stderr = ssh.exec_command(command)
            out = stdout.read().decode().strip()
            err = stderr.read().decode().strip()
            
            if err:
                logger.warning(f"Command error: {err}")
                return False, err if err else "Command execution failed"
            
            return True, out if out else "Command executed successfully"
        except Exception as e:
            logger.error(f"Execution error: {str(e)}")
            return False, f"Execution error: {str(e)}"
        finally:
            if ssh: ssh.close()
