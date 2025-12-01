"""
Docker Deployment Launcher
Manages Docker deployment with isolated venv
Operates on external MCP directories via --path parameter
"""

import sys
import argparse
from pathlib import Path
from typing import List

# Add parent directory to path for imports
TOOL_ROOT = Path(__file__).parent.parent.parent  # deploy-mcp-docker directory
sys.path.insert(0, str(TOOL_ROOT))

from launcher.core import VenvManager, RemoteDockerManager, success, error, info, header


def main():
    parser = argparse.ArgumentParser(
        description="Docker Deployment Launcher for MCPs",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Deploy dice roller to Docker (Windows)
  python docker_deploy_launcher.py deploy dice-roller --path G:/Coding/mcpserver/dice

  # Deploy from Linux/Mac path
  python docker_deploy_launcher.py deploy dice-roller --path /home/user/dice

  # Dry run (validation only)
  python docker_deploy_launcher.py dryrun dice-roller --path ./dice

  # Deploy with secrets
  python docker_deploy_launcher.py deploy dice-roller --path ./dice --api-key YOUR_KEY

Environment Variables:
  LAUNCHER_FORCE_RECREATE - Force venv recreation (1/true/yes)
        """
    )

    parser.add_argument(
        'command',
        choices=['deploy', 'verify', 'dryrun', 'validate', 'clean'],
        help='Command to execute'
    )

    parser.add_argument(
        'mcp_name',
        help='Name of the MCP server'
    )

    parser.add_argument(
        '--path',
        required=True,
        help='Path to MCP directory (REQUIRED)'
    )

    parser.add_argument(
        '--api-key',
        help='API key secret',
        default=None
    )

    parser.add_argument(
        '--db-password',
        help='Database password',
        default=None
    )

    parser.add_argument(
        '--token',
        help='Authentication token',
        default=None
    )

    parser.add_argument(
        '--secrets',
        nargs='*',
        help='Additional secrets as KEY=VALUE',
        default=[]
    )

    parser.add_argument(
        '--no-build',
        action='store_true',
        help='Skip Docker image build'
    )

    parser.add_argument(
        '--docker-host',
        help='Remote Docker host (ssh://user@host, tcp://host:port)',
        default=None
    )

    args = parser.parse_args()

    print("\n" + "="*60)
    print(f"  Docker Deployment - {args.command.upper()}")
    print("="*60 + "\n")

    # Resolve MCP path
    mcp_path = Path(args.path).resolve()

    if not mcp_path.exists():
        print(error(f"MCP path does not exist: {mcp_path}"))
        return 1

    if not mcp_path.is_dir():
        print(error(f"MCP path is not a directory: {mcp_path}"))
        return 1

    print(info(f"MCP Directory: {mcp_path}"))

    # Setup remote Docker connection
    docker_manager = RemoteDockerManager(args.docker_host)
    docker_manager.print_connection_info()

    # Validate Docker connection
    if docker_manager.is_remote:
        # Check SSH access first
        ssh_ok, ssh_msg = docker_manager.check_ssh_access()
        if not ssh_ok:
            print(error(f"SSH Access Failed: {ssh_msg}"))
            print(info("Ensure SSH key authentication is set up for the remote host"))
            return 1
        print(success(ssh_msg))

    # Validate Docker daemon access
    docker_ok, docker_msg = docker_manager.validate_connection()
    if not docker_ok:
        print(error(f"Docker Connection Failed: {docker_msg}"))
        if docker_manager.is_remote:
            print(info("Ensure Docker is installed and running on the remote host"))
            print(info("Check that the remote Docker daemon is configured for remote access"))
        else:
            print(info("Ensure Docker Desktop is installed and running"))
        return 1
    print(success(docker_msg))

    # Setup venv in the TOOL_ROOT (deploy-mcp-docker), not in MCP directory
    venv_manager = VenvManager(TOOL_ROOT, venv_name="docker_deploy_venv")

    print(info("Setting up virtual environment..."))
    requirements_file = TOOL_ROOT / "requirements.txt"

    if not venv_manager.setup(requirements_file=requirements_file):
        print(error("Failed to setup virtual environment"))
        return 1

    print(success("Virtual environment ready"))

    # Build command for deploy-mcp-docker.py
    deploy_script = TOOL_ROOT / "deploy-mcp-docker.py"

    if not deploy_script.exists():
        print(error(f"Deployment script not found: {deploy_script}"))
        return 1

    # Map launcher commands to deploy script arguments
    script_args = [args.mcp_name, '--path', str(mcp_path)]

    if args.command == 'dryrun' or args.command == 'verify':
        script_args.append('--dry-run')
    elif args.command == 'validate':
        script_args.append('--dry-run')

    # Add optional arguments
    if args.api_key:
        script_args.extend(['--api-key', args.api_key])

    if args.db_password:
        script_args.extend(['--db-password', args.db_password])

    if args.token:
        script_args.extend(['--token', args.token])

    if args.secrets:
        script_args.append('--secrets')
        script_args.extend(args.secrets)

    if args.docker_host:
        script_args.extend(['--docker-host', args.docker_host])

    if args.no_build:
        script_args.append('--no-build')

    # Execute deployment script with Docker environment
    print(info(f"Executing deployment: {args.command}"))
    print(info(f"Working directory: {mcp_path}"))
    
    # Get Docker environment (with DOCKER_HOST if remote)
    docker_env = docker_manager.get_env()
    returncode = venv_manager.run_script(deploy_script, script_args, env=docker_env)

    if returncode == 0:
        print(success(f"{args.command.capitalize()} completed successfully"))
    else:
        print(error(f"{args.command.capitalize()} failed with code {returncode}"))

    return returncode


if __name__ == "__main__":
    sys.exit(main())