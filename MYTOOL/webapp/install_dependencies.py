"""
This script installs the required dependencies for the HomeHarvest web application.
Run this script before starting the application to ensure all dependencies are installed.
"""

import subprocess
import sys
import os

def install_dependencies():
    """Install dependencies from requirements.txt"""
    print("Installing dependencies from requirements.txt...")
    
    # Get the directory of this script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Path to requirements.txt
    requirements_path = os.path.join(script_dir, 'requirements.txt')
    
    try:
        # Install dependencies using pip
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-r', requirements_path])
        print("Dependencies installed successfully!")
    except subprocess.CalledProcessError as e:
        print(f"Error installing dependencies: {e}")
        sys.exit(1)

if __name__ == "__main__":
    install_dependencies()