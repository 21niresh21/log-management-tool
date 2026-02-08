# backend/services/maven_service.py
import os
import subprocess
import logging
from typing import List, Dict, Tuple, Optional

logger = logging.getLogger(__name__)

class MavenService:
    """Service for Maven operations and Java project discovery"""
    
    @staticmethod
    def discover_modules(root_path: str) -> List[Dict[str, str]]:
        """
        Discover Maven modules in a root directory.
        A module is defined as a directory containing 'pom.xml' and 'src/'.
        """
        modules = []
        if not os.path.exists(root_path):
            return []

        for root, dirs, files in os.walk(root_path):
            # Check if this directory has pom.xml and src/
            if "pom.xml" in files and "src" in dirs:
                # This is a buildable project
                relative_path = os.path.relpath(root, root_path)
                name = os.path.basename(root)
                modules.append({
                    "name": name,
                    "relative_path": "." if relative_path == "." else relative_path,
                    "absolute_path": os.path.abspath(root)
                })
        
        # Sort by name
        modules.sort(key=lambda x: x["name"])
        return modules

    @staticmethod
    def get_java_version(java_home: Optional[str] = None) -> str:
        """
        Get the version of Java being used
        """
        try:
            java_bin = "java"
            env = os.environ.copy()
            
            if java_home and os.path.exists(java_home):
                java_bin = os.path.join(java_home, "bin", "java")
                env["JAVA_HOME"] = java_home
                # Add bin to path to ensure maven finds correct java
                env["PATH"] = os.path.join(java_home, "bin") + os.pathsep + env.get("PATH", "")

            result = subprocess.run(
                [java_bin, "-version"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                env=env,
                shell=True
            )
            
            if result.returncode == 0:
                # Java version is usually the first line
                lines = result.stdout.strip().split("\n")
                if lines:
                    return lines[0]
            return "Unknown Java Version"
        except Exception as e:
            logger.error(f"Error getting java version: {str(e)}")
            return f"Error detecting Java: {str(e)}"

    @staticmethod
    def run_build(module_path: str, settings_xml: Optional[str] = None, java_home: Optional[str] = None) -> Tuple[bool, str, str]:
        """
        Execute mvn clean install for a specific module
        Returns: Tuple of (success, message, command_string)
        """
        command = ["mvn", "clean", "install", "-Dmaven.test.skip=true"]
        if settings_xml and os.path.exists(settings_xml):
            command.extend(["-s", settings_xml])
        
        command_str = " ".join(command)
        
        try:
            # Set up environment if java_home is provided
            env = os.environ.copy()
            if java_home and os.path.exists(java_home):
                env["JAVA_HOME"] = java_home
                # Crucial for Windows: Maven needs both JAVA_HOME and java.exe in PATH
                env["PATH"] = os.path.join(java_home, "bin") + os.pathsep + env.get("PATH", "")
                logger.info(f"Building with custom JAVA_HOME: {java_home}")

            # Start process
            process = subprocess.Popen(
                command,
                cwd=module_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                env=env,
                shell=True # Needed for Windows mvn command
            )
            
            # Capture output
            output = ""
            for line in process.stdout:
                output += line
            
            process.wait()
            
            if process.returncode == 0:
                logger.info(f"Build successful for {module_path}")
                return True, "Build Successful", command_str
            else:
                logger.error(f"Build failed for {module_path}")
                return False, f"Build Failed (Code {process.returncode})", command_str
                
        except Exception as e:
            logger.error(f"Error running maven build: {str(e)}")
            return False, f"Error: {str(e)}", command_str
