#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Enhanced MCP Docker Launcher - Swiss Army Knife Edition
Comprehensive Docker management, deployment, and troubleshooting tool

Features:
- Deploy MCPs to Docker (local & remote)
- Monitor & manage containers
- Configure remote Docker access
- MCP transport configuration (stdio, SSE, HTTP)
- Diagnostics & troubleshooting
"""

import sys
import argparse
from pathlib import Path

# Set UTF-8 encoding for Windows console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except (AttributeError, OSError):
        import codecs
        sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
        sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')
    import os
    os.system('chcp 65001 >nul 2>&1')

# Project root
PROJECT_ROOT = Path(__file__).parent

# Import management modules
sys.path.insert(0, str(PROJECT_ROOT))
from launcher.core import (
    DockerDesktopManager, MCPContainerManager, DockerDiagnostics,
    success, error, info, warning, header
)


# ===== Docker Management Commands =====

def cmd_status(args):
    """Show Docker Desktop status"""
    header("Docker Desktop Status")

    docker_mgr = DockerDesktopManager()

    # Check Docker status
    running, msg = docker_mgr.check_docker_status()
    if running:
        print(success(msg))
    else:
        print(error(msg))
        return 1

    # Show version
    version_info = docker_mgr.get_docker_version()
    if version_info:
        client = version_info.get('Client', {})
        server = version_info.get('Server', {})
        print(info(f"Client Version: {client.get('Version', 'unknown')}"))
        print(info(f"Server Version: {server.get('Version', 'unknown')}"))

    # Show current context
    current_context = docker_mgr.get_current_context()
    if current_context:
        print(info(f"Current Context: {current_context}"))

    # List contexts
    contexts = docker_mgr.list_docker_contexts()
    if contexts:
        print(info(f"\nAvailable Contexts: {len(contexts)}"))
        for ctx in contexts:
            marker = " (current)" if ctx.get('Current') else ""
            print(f"  - {ctx.get('Name', 'unknown')}{marker}")

    return 0


def cmd_list_containers(args):
    """List all Docker containers"""
    header("Docker Containers")

    mcp_mgr = MCPContainerManager()
    containers = mcp_mgr.list_containers(all_containers=args.all)

    if not containers:
        print(warning("No containers found"))
        return 0

    print(f"\nFound {len(containers)} container(s):\n")

    for container in containers:
        name = container.get('Names', 'unknown')
        status = container.get('Status', 'unknown')
        image = container.get('Image', 'unknown')

        status_color = success if 'Up' in status else error
        print(status_color(f"● {name}"))
        print(f"  Image:  {image}")
        print(f"  Status: {status}")
        print()

    return 0


def cmd_logs(args):
    """View container logs"""
    header(f"Container Logs: {args.container}")

    mcp_mgr = MCPContainerManager()
    ok, logs = mcp_mgr.get_container_logs(args.container, lines=args.lines)

    if ok:
        print(logs)
        return 0
    else:
        print(error(f"Failed to get logs: {logs}"))
        return 1


def cmd_stats(args):
    """Show container resource usage"""
    header(f"Container Stats: {args.container}")

    mcp_mgr = MCPContainerManager()
    stats = mcp_mgr.get_container_stats(args.container)

    if stats:
        print(f"CPU:     {stats.get('CPUPerc', 'N/A')}")
        print(f"Memory:  {stats.get('MemUsage', 'N/A')}")
        print(f"Mem %:   {stats.get('MemPerc', 'N/A')}")
        print(f"Net I/O: {stats.get('NetIO', 'N/A')}")
        print(f"Block I/O: {stats.get('BlockIO', 'N/A')}")
        return 0
    else:
        print(error("Failed to get container stats"))
        return 1


def cmd_start(args):
    """Start a container"""
    mcp_mgr = MCPContainerManager()
    ok, msg = mcp_mgr.start_container(args.container)

    if ok:
        print(success(msg))
        return 0
    else:
        print(error(msg))
        return 1


def cmd_stop(args):
    """Stop a container"""
    mcp_mgr = MCPContainerManager()
    ok, msg = mcp_mgr.stop_container(args.container)

    if ok:
        print(success(msg))
        return 0
    else:
        print(error(msg))
        return 1


def cmd_restart(args):
    """Restart a container"""
    mcp_mgr = MCPContainerManager()
    ok, msg = mcp_mgr.restart_container(args.container)

    if ok:
        print(success(msg))
        return 0
    else:
        print(error(msg))
        return 1


def cmd_diagnostics(args):
    """Run Docker diagnostics"""
    header("Docker System Diagnostics")

    print(info("Running diagnostics..."))
    diag = DockerDiagnostics.run_full_diagnostics()

    # Container counts
    container_count = diag.get('container_count', {})
    if container_count:
        print(success(f"\nContainers:"))
        print(f"  Total:   {container_count.get('total', 0)}")
        print(f"  Running: {container_count.get('running', 0)}")
        print(f"  Stopped: {container_count.get('stopped', 0)}")

    # Images
    image_count = diag.get('image_count', 0)
    print(f"  Images:  {image_count}")

    # Disk usage
    disk_usage = diag.get('disk_usage', {})
    if disk_usage:
        print(success("\nDisk Usage:"))
        for resource_type, data in disk_usage.items():
            size = data.get('Size', 'unknown')
            reclaimable = data.get('Reclaimable', 'unknown')
            print(f"  {resource_type}: {size} (reclaimable: {reclaimable})")

    # System info
    system_info = diag.get('system_info', {})
    if system_info:
        print(success("\nSystem Info:"))
        print(f"  OS/Arch: {system_info.get('OperatingSystem', 'unknown')} / {system_info.get('Architecture', 'unknown')}")
        print(f"  CPUs:    {system_info.get('NCPU', 'unknown')}")
        print(f"  Memory:  {system_info.get('MemTotal', 'unknown')}")

    return 0


def cmd_setup_remote(args):
    """Setup remote Docker access"""
    header("Remote Docker Setup")

    docker_mgr = DockerDesktopManager()
    ok, guide = docker_mgr.setup_ssh_remote_access(args.host)

    print(guide)
    return 0 if ok else 1


def cmd_transport_info(args):
    """Show MCP transport configurations"""
    header("MCP Transport Configurations")

    mcp_mgr = MCPContainerManager()

    print("\nAvailable Transports:\n")

    for transport, config in mcp_mgr.TRANSPORT_CONFIGS.items():
        print(success(f"● {transport.upper()}"))
        print(f"  Description: {config['description']}")
        print(f"  Requires Ports: {'Yes' if config['requires_ports'] else 'No'}")
        if config['requires_ports']:
            print(f"  Default Port: {config.get('default_port', 'N/A')}")
        print(f"  Environment: {config['env_vars']}")
        print()

    return 0


def cmd_cleanup(args):
    """Clean up unused Docker resources"""
    header("Docker Cleanup")

    if args.volumes:
        print(warning("WARNING: This will remove volumes and may delete data!"))
        confirm = input("Are you sure? (yes/no): ")
        if confirm.lower() != 'yes':
            print(info("Cleanup cancelled"))
            return 0

    print(info("Cleaning up unused resources..."))
    ok, msg = DockerDiagnostics.cleanup_unused_resources(prune_volumes=args.volumes)

    if ok:
        print(success("Cleanup completed:"))
        print(msg)
        return 0
    else:
        print(error(f"Cleanup failed: {msg}"))
        return 1


def main():
    parser = argparse.ArgumentParser(
        prog='launcher_enhanced.py',
        description='Enhanced MCP Docker Management - Swiss Army Knife Edition',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:

  Docker Status & Info:
    python launcher_enhanced.py status                  # Show Docker status
    python launcher_enhanced.py diagnostics             # Run full diagnostics

  Container Management:
    python launcher_enhanced.py list                    # List running containers
    python launcher_enhanced.py list --all              # List all containers
    python launcher_enhanced.py logs dice-roller-mcp    # View container logs
    python launcher_enhanced.py stats dice-roller-mcp   # Show resource usage
    python launcher_enhanced.py start dice-roller-mcp   # Start container
    python launcher_enhanced.py stop dice-roller-mcp    # Stop container
    python launcher_enhanced.py restart dice-roller-mcp # Restart container

  Remote Docker Setup:
    python launcher_enhanced.py setup-remote user@macbook.local

  MCP Transport Info:
    python launcher_enhanced.py transport-info          # Show transport configs

  Cleanup:
    python launcher_enhanced.py cleanup                 # Remove unused resources
    python launcher_enhanced.py cleanup --volumes       # Remove volumes too (DANGER!)

For deployment, use the main launcher.py script.
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to execute')
    subparsers.required = True

    # Status command
    parser_status = subparsers.add_parser('status', help='Show Docker Desktop status')
    parser_status.set_defaults(func=cmd_status)

    # List containers
    parser_list = subparsers.add_parser('list', help='List all Docker containers')
    parser_list.add_argument('--all', '-a', action='store_true', help='Show all containers (including stopped)')
    parser_list.set_defaults(func=cmd_list_containers)

    # Logs
    parser_logs = subparsers.add_parser('logs', help='View container logs')
    parser_logs.add_argument('container', help='Container name')
    parser_logs.add_argument('--lines', '-n', type=int, default=100, help='Number of lines to show')
    parser_logs.set_defaults(func=cmd_logs)

    # Stats
    parser_stats = subparsers.add_parser('stats', help='Show container resource usage')
    parser_stats.add_argument('container', help='Container name')
    parser_stats.set_defaults(func=cmd_stats)

    # Start
    parser_start = subparsers.add_parser('start', help='Start a container')
    parser_start.add_argument('container', help='Container name')
    parser_start.set_defaults(func=cmd_start)

    # Stop
    parser_stop = subparsers.add_parser('stop', help='Stop a container')
    parser_stop.add_argument('container', help='Container name')
    parser_stop.set_defaults(func=cmd_stop)

    # Restart
    parser_restart = subparsers.add_parser('restart', help='Restart a container')
    parser_restart.add_argument('container', help='Container name')
    parser_restart.set_defaults(func=cmd_restart)

    # Diagnostics
    parser_diag = subparsers.add_parser('diagnostics', help='Run Docker diagnostics')
    parser_diag.set_defaults(func=cmd_diagnostics)

    # Setup remote
    parser_remote = subparsers.add_parser('setup-remote', help='Setup remote Docker access')
    parser_remote.add_argument('host', help='Remote host (user@hostname)')
    parser_remote.set_defaults(func=cmd_setup_remote)

    # Transport info
    parser_transport = subparsers.add_parser('transport-info', help='Show MCP transport configurations')
    parser_transport.set_defaults(func=cmd_transport_info)

    # Cleanup
    parser_cleanup = subparsers.add_parser('cleanup', help='Clean up unused Docker resources')
    parser_cleanup.add_argument('--volumes', action='store_true', help='Also remove volumes (DANGER!)')
    parser_cleanup.set_defaults(func=cmd_cleanup)

    args = parser.parse_args()

    # Execute command
    try:
        return args.func(args)
    except KeyboardInterrupt:
        print("\n\n[CANCELLED] Operation cancelled by user")
        return 130
    except Exception as e:
        print(error(f"\nUnexpected error: {e}"))
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())