"""
Remote Docker Management
Handles SSH-based remote Docker connections
"""

import subprocess
import os
from pathlib import Path
from typing import Optional, Tuple
from .colors import success, error, info, warning


class RemoteDockerManager:
    """Manages remote Docker connections via SSH"""

    def __init__(self, docker_host: Optional[str] = None):
        """
        Initialize remote Docker manager

        Args:
            docker_host: Docker host URL (e.g., ssh://user@hostname, tcp://hostname:2376)
                        None for local Docker
        """
        self.docker_host = docker_host
        self.is_remote = docker_host is not None
        self.original_docker_host = os.environ.get('DOCKER_HOST')

    def parse_ssh_host(self) -> Tuple[Optional[str], Optional[str]]:
        """
        Parse SSH-style Docker host

        Returns:
            Tuple of (user, hostname) or (None, None) if not SSH
        """
        if not self.docker_host or not self.docker_host.startswith('ssh://'):
            return None, None

        # Parse ssh://user@hostname or ssh://hostname
        host_part = self.docker_host.replace('ssh://', '')

        if '@' in host_part:
            user, hostname = host_part.split('@', 1)
            return user, hostname
        else:
            return None, host_part

    def validate_connection(self) -> Tuple[bool, str]:
        """
        Validate Docker daemon is accessible

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            # Set DOCKER_HOST if remote
            env = os.environ.copy()
            if self.is_remote:
                env['DOCKER_HOST'] = self.docker_host
                print(info(f"Testing remote Docker connection: {self.docker_host}"))
            else:
                print(info("Testing local Docker connection"))

            # Test Docker connection
            result = subprocess.run(
                ['docker', 'version', '--format', '{{.Server.Version}}'],
                capture_output=True,
                text=True,
                env=env,
                timeout=10
            )

            if result.returncode == 0:
                version = result.stdout.strip()
                if self.is_remote:
                    return True, f"Remote Docker daemon accessible (version {version})"
                else:
                    return True, f"Local Docker daemon accessible (version {version})"
            else:
                error_msg = result.stderr.strip() or "Unknown error"
                return False, f"Docker daemon not accessible: {error_msg}"

        except subprocess.TimeoutExpired:
            return False, "Connection timeout - Docker daemon not responding"
        except FileNotFoundError:
            return False, "Docker command not found - is Docker installed?"
        except Exception as e:
            return False, f"Connection error: {str(e)}"

    def check_ssh_access(self) -> Tuple[bool, str]:
        """
        Check SSH access to remote host (if SSH connection)

        Returns:
            Tuple of (success: bool, message: str)
        """
        user, hostname = self.parse_ssh_host()

        if not hostname:
            return True, "Not an SSH connection"

        try:
            print(info(f"Testing SSH access to {hostname}..."))

            ssh_cmd = ['ssh', '-o', 'ConnectTimeout=5', '-o', 'BatchMode=yes']
            if user:
                ssh_cmd.append(f'{user}@{hostname}')
            else:
                ssh_cmd.append(hostname)
            ssh_cmd.extend(['echo', 'SSH OK'])

            result = subprocess.run(
                ssh_cmd,
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0:
                return True, f"SSH access to {hostname} successful"
            else:
                error_msg = result.stderr.strip()
                if 'Permission denied' in error_msg:
                    return False, f"SSH authentication failed for {hostname}"
                elif 'Could not resolve hostname' in error_msg:
                    return False, f"Cannot resolve hostname: {hostname}"
                elif 'Connection refused' in error_msg:
                    return False, f"SSH connection refused by {hostname}"
                else:
                    return False, f"SSH error: {error_msg}"

        except subprocess.TimeoutExpired:
            return False, f"SSH connection timeout to {hostname}"
        except FileNotFoundError:
            return False, "SSH command not found - is OpenSSH installed?"
        except Exception as e:
            return False, f"SSH error: {str(e)}"

    def get_env(self) -> dict:
        """
        Get environment variables with DOCKER_HOST set

        Returns:
            Environment dict with DOCKER_HOST configured
        """
        env = os.environ.copy()
        if self.is_remote:
            env['DOCKER_HOST'] = self.docker_host
        return env

    def print_connection_info(self):
        """Print connection information"""
        if self.is_remote:
            print(info(f"Docker Host: {self.docker_host} (REMOTE)"))
            user, hostname = self.parse_ssh_host()
            if hostname:
                print(info(f"SSH Target: {user}@{hostname}" if user else f"SSH Target: {hostname}"))
        else:
            print(info("Docker Host: Local Docker Desktop"))

    def restore_docker_host(self):
        """Restore original DOCKER_HOST environment variable"""
        if self.original_docker_host:
            os.environ['DOCKER_HOST'] = self.original_docker_host
        elif 'DOCKER_HOST' in os.environ:
            del os.environ['DOCKER_HOST']


def validate_docker_host_format(docker_host: str) -> Tuple[bool, str]:
    """
    Validate Docker host format

    Args:
        docker_host: Docker host string

    Returns:
        Tuple of (valid: bool, message: str)
    """
    if not docker_host:
        return False, "Docker host cannot be empty"

    # SSH format: ssh://user@hostname or ssh://hostname
    if docker_host.startswith('ssh://'):
        host_part = docker_host.replace('ssh://', '')
        if not host_part:
            return False, "SSH host format: ssh://user@hostname or ssh://hostname"
        return True, "Valid SSH Docker host format"

    # TCP format: tcp://hostname:port
    if docker_host.startswith('tcp://'):
        if ':' not in docker_host:
            return False, "TCP host format: tcp://hostname:2376"
        return True, "Valid TCP Docker host format"

    # Unix socket: unix:///path/to/socket
    if docker_host.startswith('unix://'):
        return True, "Valid Unix socket Docker host format"

    return False, f"Invalid Docker host format. Use ssh://user@host, tcp://host:port, or unix:///path"