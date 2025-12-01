"""
Docker Desktop Manager
Comprehensive Docker management for local and remote setups
"""

import os
import json
import subprocess
import platform
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from .colors import success, error, info, warning, header


class DockerDesktopManager:
    """Manages Docker Desktop configuration and remote access"""

    def __init__(self):
        self.os_type = platform.system().lower()
        self.docker_config_dir = self._get_docker_config_dir()

    def _get_docker_config_dir(self) -> Path:
        """Get Docker config directory for current OS"""
        return Path.home() / '.docker'

    def check_docker_status(self) -> Tuple[bool, str]:
        """Check if Docker Desktop is running"""
        try:
            result = subprocess.run(
                ['docker', 'info'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                return True, "Docker Desktop is running"
            return False, "Docker Desktop not responding"
        except Exception as e:
            return False, f"Docker check failed: {e}"

    def get_docker_version(self) -> Dict[str, str]:
        """Get Docker client and server versions"""
        try:
            result = subprocess.run(
                ['docker', 'version', '--format', '{{json .}}'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                return json.loads(result.stdout)
            return {}
        except Exception:
            return {}

    def setup_ssh_remote_access(self, remote_host: str) -> Tuple[bool, str]:
        """Guide for setting up SSH-based Docker remote access"""
        guide = f"""
SSH-Based Docker Remote Access Setup (Recommended)

Prerequisites:
1. SSH access to remote host with key-based auth
2. User is in 'docker' group on remote host

Setup Steps:

1. Test SSH access:
   ssh {remote_host} "docker ps"

2. If permission denied, add user to docker group:
   ssh {remote_host} "sudo usermod -aG docker $USER"
   # Then logout and login again

3. Set up Docker context:
   docker context create remote-{remote_host.split('@')[-1]} \\
     --docker "host=ssh://{remote_host}"

4. Use the context:
   docker context use remote-{remote_host.split('@')[-1]}
   docker ps  # Now runs on remote host

5. Switch back to local:
   docker context use default

6. Use with launcher:
   python launcher.py deploy dice-roller \\
     --path ./dice \\
     --docker-host ssh://{remote_host}

Benefits:
✅ Secure (uses SSH encryption)
✅ No Docker daemon configuration changes
✅ Works through firewalls
✅ Standard SSH port (22)
"""
        return True, guide

    def list_docker_contexts(self) -> List[Dict]:
        """List all Docker contexts"""
        try:
            result = subprocess.run(
                ['docker', 'context', 'ls', '--format', '{{json .}}'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                contexts = []
                for line in result.stdout.strip().split('\n'):
                    if line:
                        contexts.append(json.loads(line))
                return contexts
            return []
        except Exception:
            return []

    def get_current_context(self) -> Optional[str]:
        """Get current Docker context"""
        try:
            result = subprocess.run(
                ['docker', 'context', 'show'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                return result.stdout.strip()
            return None
        except Exception:
            return None


class MCPContainerManager:
    """Manages MCP containers and transport configurations"""

    TRANSPORT_CONFIGS = {
        'stdio': {
            'description': 'Standard I/O (default, most compatible)',
            'requires_ports': False,
            'docker_args': ['-i', '--tty'],
            'env_vars': {'MCP_TRANSPORT': 'stdio'}
        },
        'sse': {
            'description': 'Server-Sent Events (HTTP streaming)',
            'requires_ports': True,
            'default_port': 3000,
            'docker_args': ['-p', '3000:3000'],
            'env_vars': {'MCP_TRANSPORT': 'sse', 'MCP_PORT': '3000'}
        },
        'http': {
            'description': 'HTTP REST API',
            'requires_ports': True,
            'default_port': 3000,
            'docker_args': ['-p', '3000:3000'],
            'env_vars': {'MCP_TRANSPORT': 'http', 'MCP_PORT': '3000'}
        }
    }

    def list_mcp_containers(self, all_containers: bool = False) -> List[Dict]:
        """List all containers (legacy method name, now returns all containers)"""
        return self.list_containers(all_containers)

    def list_containers(self, all_containers: bool = False) -> List[Dict]:
        """List all Docker containers"""
        try:
            cmd = ['docker', 'ps', '--format', '{{json .}}']
            if all_containers:
                cmd.append('-a')

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=5
            )

            if result.returncode == 0:
                containers = []
                for line in result.stdout.strip().split('\n'):
                    if line:
                        container = json.loads(line)
                        containers.append(container)
                return containers
            return []
        except Exception:
            return []

    def get_container_details(self, container_name: str) -> Optional[Dict]:
        """Get detailed container information"""
        try:
            result = subprocess.run(
                ['docker', 'inspect', container_name],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                data = json.loads(result.stdout)
                return data[0] if data else None
            return None
        except Exception:
            return None

    def get_container_stats(self, container_name: str) -> Optional[Dict]:
        """Get container resource usage stats"""
        try:
            result = subprocess.run(
                ['docker', 'stats', container_name, '--no-stream', '--format', '{{json .}}'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                return json.loads(result.stdout)
            return None
        except Exception:
            return None

    def get_container_logs(self, container_name: str, lines: int = 100) -> Tuple[bool, str]:
        """Get container logs"""
        try:
            cmd = ['docker', 'logs', container_name, '--tail', str(lines)]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0:
                return True, result.stdout + result.stderr
            return False, result.stderr
        except Exception as e:
            return False, str(e)

    def start_container(self, container_name: str) -> Tuple[bool, str]:
        """Start a stopped container"""
        try:
            result = subprocess.run(
                ['docker', 'start', container_name],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                return True, f"Container {container_name} started"
            return False, result.stderr
        except Exception as e:
            return False, str(e)

    def stop_container(self, container_name: str, timeout: int = 10) -> Tuple[bool, str]:
        """Stop a running container"""
        try:
            result = subprocess.run(
                ['docker', 'stop', '-t', str(timeout), container_name],
                capture_output=True,
                text=True,
                timeout=timeout + 5
            )
            if result.returncode == 0:
                return True, f"Container {container_name} stopped"
            return False, result.stderr
        except Exception as e:
            return False, str(e)

    def restart_container(self, container_name: str) -> Tuple[bool, str]:
        """Restart a container"""
        try:
            result = subprocess.run(
                ['docker', 'restart', container_name],
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode == 0:
                return True, f"Container {container_name} restarted"
            return False, result.stderr
        except Exception as e:
            return False, str(e)

    def get_transport_config(self, transport: str) -> Optional[Dict]:
        """Get configuration for MCP transport type"""
        return self.TRANSPORT_CONFIGS.get(transport.lower())


class DockerDiagnostics:
    """Docker system diagnostics and troubleshooting"""

    @staticmethod
    def run_full_diagnostics() -> Dict[str, any]:
        """Run comprehensive Docker diagnostics"""
        diagnostics = {
            'docker_version': DockerDiagnostics.get_docker_version(),
            'system_info': DockerDiagnostics.get_system_info(),
            'disk_usage': DockerDiagnostics.get_disk_usage(),
            'container_count': DockerDiagnostics.get_container_count(),
            'image_count': DockerDiagnostics.get_image_count(),
        }
        return diagnostics

    @staticmethod
    def get_docker_version() -> Dict:
        """Get Docker version information"""
        try:
            result = subprocess.run(
                ['docker', 'version', '--format', '{{json .}}'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                return json.loads(result.stdout)
            return {}
        except Exception:
            return {}

    @staticmethod
    def get_system_info() -> Dict:
        """Get Docker system information"""
        try:
            result = subprocess.run(
                ['docker', 'info', '--format', '{{json .}}'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                return json.loads(result.stdout)
            return {}
        except Exception:
            return {}

    @staticmethod
    def get_disk_usage() -> Dict:
        """Get Docker disk usage"""
        try:
            result = subprocess.run(
                ['docker', 'system', 'df', '--format', '{{json .}}'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                usage = {}
                for line in result.stdout.strip().split('\n'):
                    if line:
                        data = json.loads(line)
                        usage[data.get('Type', 'unknown')] = data
                return usage
            return {}
        except Exception:
            return {}

    @staticmethod
    def get_container_count() -> Dict[str, int]:
        """Get container counts by status"""
        try:
            result = subprocess.run(
                ['docker', 'ps', '-a', '--format', '{{.Status}}'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                statuses = result.stdout.strip().split('\n')
                running = sum(1 for s in statuses if s.startswith('Up'))
                stopped = sum(1 for s in statuses if 'Exited' in s)
                return {'total': len(statuses), 'running': running, 'stopped': stopped}
            return {}
        except Exception:
            return {}

    @staticmethod
    def get_image_count() -> int:
        """Get total image count"""
        try:
            result = subprocess.run(
                ['docker', 'images', '-q'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                images = [img for img in result.stdout.strip().split('\n') if img]
                return len(images)
            return 0
        except Exception:
            return 0

    @staticmethod
    def cleanup_unused_resources(prune_volumes: bool = False) -> Tuple[bool, str]:
        """Clean up unused Docker resources"""
        try:
            # Prune containers, networks, images
            result = subprocess.run(
                ['docker', 'system', 'prune', '-a', '-f'],
                capture_output=True,
                text=True,
                timeout=60
            )

            message = result.stdout

            # Optionally prune volumes (dangerous!)
            if prune_volumes:
                result = subprocess.run(
                    ['docker', 'volume', 'prune', '-f'],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                message += '\n' + result.stdout

            return True, message
        except Exception as e:
            return False, str(e)

    @staticmethod
    def list_images(all_images: bool = True) -> List[Dict]:
        """List all Docker images"""
        try:
            cmd = ['docker', 'images', '--format', '{{json .}}']
            if all_images:
                cmd.append('-a')

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0:
                images = []
                for line in result.stdout.strip().split('\n'):
                    if line:
                        images.append(json.loads(line))
                return images
            return []
        except Exception:
            return []

    @staticmethod
    def list_images_by_pattern(pattern: str) -> List[Dict]:
        """Find Docker images matching pattern"""
        all_images = DockerDiagnostics.list_images()
        matching = []
        pattern_lower = pattern.lower()

        for image in all_images:
            repo = image.get('Repository', '').lower()
            tag = image.get('Tag', '').lower()
            image_id = image.get('ID', '').lower()

            if (pattern_lower in repo or
                pattern_lower in tag or
                pattern_lower in image_id):
                matching.append(image)

        return matching

    @staticmethod
    def list_containers_by_pattern(pattern: str, all_containers: bool = True) -> List[Dict]:
        """Find Docker containers matching pattern"""
        try:
            cmd = ['docker', 'ps', '--format', '{{json .}}']
            if all_containers:
                cmd.append('-a')

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0:
                all_containers_list = []
                for line in result.stdout.strip().split('\n'):
                    if line:
                        all_containers_list.append(json.loads(line))

                # Filter by pattern
                matching = []
                pattern_lower = pattern.lower()

                for container in all_containers_list:
                    names = container.get('Names', '').lower()
                    image = container.get('Image', '').lower()
                    container_id = container.get('ID', '').lower()

                    if (pattern_lower in names or
                        pattern_lower in image or
                        pattern_lower in container_id):
                        matching.append(container)

                return matching
            return []
        except Exception:
            return []

    @staticmethod
    def remove_containers(container_ids: List[str], force: bool = False) -> Tuple[bool, str]:
        """Remove specific containers"""
        if not container_ids:
            return True, "No containers to remove"

        try:
            cmd = ['docker', 'rm']
            if force:
                cmd.append('-f')
            cmd.extend(container_ids)

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60
            )

            if result.returncode == 0:
                return True, f"Removed {len(container_ids)} container(s): {', '.join(container_ids)}"
            else:
                return False, result.stderr
        except Exception as e:
            return False, str(e)

    @staticmethod
    def remove_images(image_ids: List[str], force: bool = False) -> Tuple[bool, str]:
        """Remove specific images"""
        if not image_ids:
            return True, "No images to remove"

        try:
            cmd = ['docker', 'rmi']
            if force:
                cmd.append('-f')
            cmd.extend(image_ids)

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120
            )

            if result.returncode == 0:
                return True, f"Removed {len(image_ids)} image(s)"
            else:
                return False, result.stderr
        except Exception as e:
            return False, str(e)

    @staticmethod
    def prune_build_cache() -> Tuple[bool, str]:
        """Prune Docker build cache"""
        try:
            result = subprocess.run(
                ['docker', 'builder', 'prune', '-a', '-f'],
                capture_output=True,
                text=True,
                timeout=60
            )

            if result.returncode == 0:
                return True, result.stdout
            else:
                return False, result.stderr
        except Exception as e:
            return False, str(e)

    @staticmethod
    def get_space_summary() -> Dict:
        """Get comprehensive Docker space usage summary"""
        try:
            result = subprocess.run(
                ['docker', 'system', 'df', '--format', '{{json .}}'],
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0:
                summary = {}
                total_size = 0
                total_reclaimable = 0

                for line in result.stdout.strip().split('\n'):
                    if line:
                        data = json.loads(line)
                        resource_type = data.get('Type', 'unknown')
                        summary[resource_type] = data

                        # Parse sizes (format: "1.5GB")
                        size_str = data.get('Size', '0B')
                        reclaimable_str = data.get('Reclaimable', '0B')

                        summary[resource_type]['parsed'] = {
                            'size': size_str,
                            'reclaimable': reclaimable_str
                        }

                return summary
            return {}
        except Exception:
            return {}