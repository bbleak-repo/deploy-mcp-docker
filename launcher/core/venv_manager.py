"""
Virtual Environment Manager
Creates and manages isolated Python virtual environments
"""

import os
import sys
import subprocess
import venv
from pathlib import Path
from typing import Optional, List

from .colors import success, error, info, warning


class VenvManager:
    """Manages virtual environment creation and package installation"""

    def __init__(self, project_root: Path, venv_name: str = "launcher_venv"):
        self.project_root = project_root
        self.venv_name = venv_name
        self.venv_path = project_root / venv_name
        self.force_recreate = os.getenv('LAUNCHER_FORCE_RECREATE', '').lower() in ('1', 'true', 'yes')

    def get_python_executable(self) -> Path:
        """Get the path to the Python executable in the venv"""
        if sys.platform == "win32":
            return self.venv_path / "Scripts" / "python.exe"
        else:
            return self.venv_path / "bin" / "python"

    def get_pip_executable(self) -> Path:
        """Get the path to pip in the venv"""
        if sys.platform == "win32":
            return self.venv_path / "Scripts" / "pip.exe"
        else:
            return self.venv_path / "bin" / "pip"

    def exists(self) -> bool:
        """Check if venv exists"""
        python_exe = self.get_python_executable()
        return python_exe.exists()

    def create(self) -> bool:
        """Create virtual environment"""
        try:
            if self.exists() and not self.force_recreate:
                print(info(f"Virtual environment already exists: {self.venv_path}"))
                return True

            if self.exists() and self.force_recreate:
                print(warning(f"Forcing recreation of venv: {self.venv_name}"))
                import shutil
                shutil.rmtree(self.venv_path)

            print(info(f"Creating virtual environment: {self.venv_name}..."))
            venv.create(self.venv_path, with_pip=True, clear=True)
            print(success(f"Virtual environment created at: {self.venv_path}"))
            return True

        except Exception as e:
            print(error(f"Failed to create virtual environment: {e}"))
            return False

    def install_packages(self, packages: List[str], requirements_file: Optional[Path] = None) -> bool:
        """Install packages in the venv"""
        try:
            pip_exe = self.get_pip_executable()

            # Upgrade pip first
            print(info("Upgrading pip..."))
            result = subprocess.run(
                [str(pip_exe), "install", "--upgrade", "pip"],
                capture_output=True,
                text=True,
                cwd=str(self.project_root)
            )

            if result.returncode != 0:
                print(warning("Could not upgrade pip (non-critical)"))

            # Install from requirements file
            if requirements_file and requirements_file.exists():
                print(info(f"Installing packages from {requirements_file.name}..."))
                result = subprocess.run(
                    [str(pip_exe), "install", "-r", str(requirements_file)],
                    capture_output=True,
                    text=True,
                    cwd=str(self.project_root)
                )

                if result.returncode != 0:
                    print(error(f"Failed to install from requirements file:\n{result.stderr}"))
                    return False

                print(success("Packages installed from requirements file"))

            # Install individual packages
            if packages:
                print(info(f"Installing packages: {', '.join(packages)}..."))
                result = subprocess.run(
                    [str(pip_exe), "install"] + packages,
                    capture_output=True,
                    text=True,
                    cwd=str(self.project_root)
                )

                if result.returncode != 0:
                    print(error(f"Failed to install packages:\n{result.stderr}"))
                    return False

                print(success("Packages installed successfully"))

            return True

        except Exception as e:
            print(error(f"Failed to install packages: {e}"))
            return False

    def run_script(self, script_path: Path, args: List[str], env: Optional[dict] = None) -> int:
        """Run a Python script in the venv with optional environment variables"""
        try:
            python_exe = self.get_python_executable()

            if not python_exe.exists():
                print(error(f"Python executable not found: {python_exe}"))
                return 1

            cmd = [str(python_exe), str(script_path)] + args

            print(info(f"Executing: {' '.join(cmd)}"))

            # Use provided env or default to os.environ
            run_env = env if env is not None else os.environ.copy()

            result = subprocess.run(
                cmd,
                cwd=str(self.project_root),
                env=run_env
            )

            return result.returncode

        except Exception as e:
            print(error(f"Failed to run script: {e}"))
            return 1

    def setup(self, packages: Optional[List[str]] = None, requirements_file: Optional[Path] = None) -> bool:
        """Complete setup: create venv and install packages"""
        if not self.create():
            return False

        if packages or requirements_file:
            if not self.install_packages(packages or [], requirements_file):
                return False

        return True