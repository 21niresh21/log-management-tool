# backend/services/log_service.py
import os
import re
import json
from datetime import datetime
from typing import List, Dict, Optional, Set
import logging

logger = logging.getLogger(__name__)

class LogService:
    # Pattern to match the log header
    LOG_PATTERN = re.compile(r'^\[(?P<timestamp>\d{2}:\d{2}:\d{2}\.\d{3})\]\s+(?P<level>\w+)\s+-\[(?P<thread>.*?)\]-\s+(?P<module>.*?)\s+:\s+-\s+(?P<message>.*)')

    @staticmethod
    def scan_modules(file_path: str) -> List[str]:
        """Scan a log file to extract all unique modules"""
        if not os.path.exists(file_path):
            return []
            
        modules = set()
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                for line in f:
                    match = LogService.LOG_PATTERN.match(line)
                    if match:
                        modules.add(match.group('module'))
            return sorted(list(modules))
        except Exception as e:
            logger.error(f"Error scanning modules: {str(e)}")
            return []

    @staticmethod
    def filter_log(file_path: str, config: Dict):
        """
        Filter a log file based on a configuration dictionary.
        Exactly as implemented in log-tool.
        """
        if not os.path.exists(file_path):
            return False, f"File not found: {file_path}"

        selected_modules = set(config.get('selected_modules', []))
        keywords = [k.lower() for k in config.get('custom_keywords', []) if k.strip()]
        included_levels = set(config.get('included_levels', ["INFO", "ERROR", "FATAL", "WARN"]))
        always_keep_errors = config.get('always_keep_errors', True)
        
        filtered_lines = []
        temp_path = file_path + ".tmp"

        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f_in, \
                 open(temp_path, 'w', encoding='utf-8') as f_out:
                
                keep_next_lines = False 
                count = 0
                for line in f_in:
                    line_lower = line.lower()
                    match = LogService.LOG_PATTERN.match(line)
                    keep_this_line = False
                    
                    # Safety guard check (Always Keep Errors)
                    if always_keep_errors:
                        if "error" in line_lower or "fatal" in line_lower or "exception" in line_lower:
                            keep_this_line = True
                    
                    # Module and Level check
                    if not keep_this_line and match:
                        level = match.group('level')
                        module = match.group('module')
                        
                        # Match module exactly or as a prefix
                        is_selected_module = any(module.startswith(m) for m in selected_modules) if selected_modules else True
                        is_included_level = level in included_levels if included_levels else True
                        
                        if is_selected_module and is_included_level:
                            keep_this_line = True
                    
                    # Keyword check
                    if not keep_this_line and keywords:
                        if any(k in line_lower for k in keywords):
                            keep_this_line = True
                    
                    if keep_this_line:
                        f_out.write(line)
                        keep_next_lines = True
                        count += 1
                    else:
                        # Multi-line match (e.g., stack traces)
                        if keep_next_lines and not match:
                            f_out.write(line)
                            count += 1
                        else:
                            keep_next_lines = False

            # Replace original with filtered
            os.replace(temp_path, file_path)
            return True, f"Filtered {count} lines"
        except Exception as e:
            if os.path.exists(temp_path):
                os.remove(temp_path)
            logger.error(f"Error filtering log: {str(e)}")
            return False, str(e)

    @staticmethod
    def get_local_logs(logs_dir: str) -> List[Dict]:
        """Get all logs from the local directory structure"""
        if not os.path.exists(logs_dir):
            return []
            
        logs = []
        for device_folder in os.listdir(logs_dir):
            device_path = os.path.join(logs_dir, device_folder)
            if os.path.isdir(device_path):
                for filename in os.listdir(device_path):
                    if filename.endswith('.log'):
                        file_path = os.path.join(device_path, filename)
                        stat = os.stat(file_path)
                        logs.append({
                            "device": device_folder,
                            "filename": filename,
                            "path": file_path,
                            "size": stat.st_size,
                            "modified": datetime.fromtimestamp(stat.st_mtime).isoformat()
                        })
        return logs

    @staticmethod
    def rename_log(device_dir: str, old_filename: str, new_filename: str) -> tuple[bool, str]:
        """Rename a log file on disk"""
        try:
            old_path = os.path.join(device_dir, old_filename)
            new_path = os.path.join(device_dir, new_filename)
            
            if not os.path.exists(old_path):
                return False, "Original file not found"
            
            if os.path.exists(new_path):
                return False, "Target filename already exists"
                
            os.rename(old_path, new_path)
            return True, "File renamed successfully"
        except Exception as e:
            logger.error(f"Error renaming log: {str(e)}")
            return False, str(e)
