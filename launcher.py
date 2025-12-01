#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MCP Docker Deployment Launcher
Standalone tool for deploying MCP servers to Docker

Usage:
    launcher.py deploy <mcp_name> --path <mcp_dir> [options]
    launcher.py verify <mcp_name> --path <mcp_dir>
    launcher.py dryrun <mcp_name> --path <mcp_dir>

Examples:
    # Deploy dice roller from specific path (Windows)
    launcher.py deploy dice-roller --path G:\\Coding\\mcpserver\\dice

    # Deploy with forward slashes (cross-platform)
    launcher.py deploy dice-roller --path G:/Coding/mcpserver/dice

    # Deploy from Linux/Mac path
    launcher.py deploy dice-roller --path /home/user/projects/dice

    # Deploy with secrets
    launcher.py deploy dice-roller --path ./dice --api-key YOUR_KEY

Environment Variables:
    LAUNCHER_FORCE_RECREATE - Force recreation of virtual environment (1/true/yes)
"""

import sys
import os
import subprocess
import argparse
from pathlib import Path

# Set UTF-8 encoding for Windows console
if sys.platform == "win32":
    try:
        # Try to set UTF-8 mode
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except (AttributeError, OSError):
        # Fallback for older Python or restricted environments
        import codecs
        sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
        sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')
    # Set console to UTF-8
    os.system('chcp 65001 >nul 2>&1')

# Project root (the deploy-mcp-docker directory)
PROJECT_ROOT = Path(__file__).parent

# Import remote Docker validation
sys.path.insert(0, str(PROJECT_ROOT))
from launcher.core import validate_docker_host_format

# ASCII Art Header
HEADER = """
================================================================

          MCP DOCKER DEPLOYMENT LAUNCHER

       Standalone Docker Deployment Tool for MCPs

================================================================
"""


def print_header():
    """Print the launcher header"""
    try:
        print(HEADER)
    except UnicodeEncodeError:
        # Fallback to ASCII-only header
        print("\n" + "="*60)
        print("     MCP DOCKER DEPLOYMENT LAUNCHER")
        print("  Standalone Docker Deployment Tool")
        print("="*60 + "\n")


def run_docker_launcher(args_list):
    """Run the Docker deployment launcher"""
    launcher_script = PROJECT_ROOT / "launcher" / "docker" / "docker_deploy_launcher.py"

    if not launcher_script.exists():
        print(f"[ERROR] Docker launcher not found at {launcher_script}")
        return 1

    cmd = [sys.executable, str(launcher_script)] + args_list

    result = subprocess.run(cmd)
    return result.returncode


def write_csv_log(csv_file, file_exists, timestamp, pattern, containers_removed,
                  images_removed, cache_cleared, space_freed, success, error_count, notes):
    """Write cleanup operation to CSV history log"""
    import csv

    # CSV columns
    fieldnames = [
        'Timestamp',
        'Pattern',
        'Containers_Removed',
        'Images_Removed',
        'Cache_Cleared',
        'Space_Freed',
        'Success',
        'Error_Count',
        'Notes'
    ]

    # Append to CSV
    with open(csv_file, 'a', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)

        # Write header if new file
        if not file_exists:
            writer.writeheader()

        # Write row
        writer.writerow({
            'Timestamp': timestamp,
            'Pattern': pattern,
            'Containers_Removed': containers_removed,
            'Images_Removed': images_removed,
            'Cache_Cleared': 'Yes' if cache_cleared else 'No',
            'Space_Freed': space_freed,
            'Success': 'Yes' if success else 'No',
            'Error_Count': error_count,
            'Notes': notes
        })


def handle_docker_cleanup(args):
    """Handle Docker cleanup command"""
    from launcher.core import DockerDiagnostics
    import json
    from datetime import datetime

    print("\n" + "="*60)
    print("  DOCKER CLEANUP TOOL")
    print("="*60 + "\n")

    # Setup logging
    logs_dir = PROJECT_ROOT / "logs"
    logs_dir.mkdir(exist_ok=True)

    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    timestamp_iso = datetime.now().isoformat()

    # JSON log (per operation, detailed)
    json_log_file = logs_dir / f"docker_cleanup_{timestamp_str}.json"

    # CSV log (cumulative history, human-readable)
    csv_log_file = logs_dir / "docker_cleanup_history.csv"
    csv_exists = csv_log_file.exists()

    cleanup_log = {
        "timestamp": timestamp_iso,
        "command": "cleanup-docker",
        "arguments": {
            "pattern": args.pattern,
            "images": args.images,
            "containers": args.containers,
            "cache": args.cache,
            "all": args.all,
            "dry_run": args.dry_run,
            "force": args.force
        },
        "operations": [],
        "errors": [],
        "summary": {}
    }

    # Check Docker is running
    try:
        result = subprocess.run(['docker', 'info'], capture_output=True, timeout=5)
        if result.returncode != 0:
            print("[ERROR] Docker is not running. Please start Docker Desktop.")
            cleanup_log["errors"].append("Docker is not running")
            json_log_file.write_text(json.dumps(cleanup_log, indent=2))
            return 1
    except Exception as e:
        print(f"[ERROR] Cannot connect to Docker: {e}")
        cleanup_log["errors"].append(f"Cannot connect to Docker: {e}")
        json_log_file.write_text(json.dumps(cleanup_log, indent=2))
        return 1

    # Get initial space usage
    print("[INFO] Analyzing Docker space usage...\n")
    initial_space = DockerDiagnostics.get_space_summary()

    cleanup_log["initial_space"] = initial_space

    if initial_space:
        print("[INFO] Current Docker space usage:")
        for resource_type, data in initial_space.items():
            size = data.get('Size', 'unknown')
            reclaimable = data.get('Reclaimable', 'unknown')
            print(f"  {resource_type:12} {size:15} (reclaimable: {reclaimable})")
        print()

    print(f"[INFO] JSON log: {json_log_file}")
    print(f"[INFO] CSV history: {csv_log_file}")
    print()

    # Determine what to clean
    containers_to_remove = []
    images_to_remove = []
    clear_cache = args.cache or args.all
    clear_all = args.all

    # Pattern-based cleanup
    if args.pattern and (args.containers or args.images):
        print(f"[INFO] Searching for pattern: '{args.pattern}'\n")

        if args.containers:
            print("[INFO] Finding matching containers...")
            containers = DockerDiagnostics.list_containers_by_pattern(args.pattern, all_containers=True)
            if containers:
                print(f"[INFO] Found {len(containers)} container(s):\n")
                containers_found = []
                for container in containers:
                    name = container.get('Names', 'unknown')
                    status = container.get('Status', 'unknown')
                    image = container.get('Image', 'unknown')
                    container_id = container.get('ID', 'unknown')
                    print(f"  - {name}")
                    print(f"    ID:     {container_id}")
                    print(f"    Image:  {image}")
                    print(f"    Status: {status}")
                    containers_to_remove.append(container_id)
                    containers_found.append({
                        "name": name,
                        "id": container_id,
                        "image": image,
                        "status": status
                    })
                cleanup_log["containers_found"] = containers_found
                print()
            else:
                print(f"[INFO] No containers found matching '{args.pattern}'\n")
                cleanup_log["containers_found"] = []

        if args.images:
            print("[INFO] Finding matching images...")
            images = DockerDiagnostics.list_images_by_pattern(args.pattern)
            if images:
                print(f"[INFO] Found {len(images)} image(s):\n")
                images_found = []
                for image in images:
                    repo = image.get('Repository', 'unknown')
                    tag = image.get('Tag', 'unknown')
                    size = image.get('Size', 'unknown')
                    image_id = image.get('ID', 'unknown')
                    print(f"  - {repo}:{tag}")
                    print(f"    ID:   {image_id}")
                    print(f"    Size: {size}")
                    images_to_remove.append(image_id)
                    images_found.append({
                        "repository": repo,
                        "tag": tag,
                        "id": image_id,
                        "size": size
                    })
                cleanup_log["images_found"] = images_found
                print()
            else:
                print(f"[INFO] No images found matching '{args.pattern}'\n")
                cleanup_log["images_found"] = []

    # Dry run - just show what would be removed
    if args.dry_run:
        print("[DRY RUN] No changes will be made\n")
        print("[INFO] Summary of what would be removed:")
        if containers_to_remove:
            print(f"  - {len(containers_to_remove)} container(s)")
        if images_to_remove:
            print(f"  - {len(images_to_remove)} image(s)")
        if clear_cache:
            print(f"  - Docker build cache")
        if clear_all:
            print(f"  - All unused Docker resources")
        print()

        cleanup_log["dry_run_summary"] = {
            "containers_count": len(containers_to_remove),
            "images_count": len(images_to_remove),
            "clear_cache": clear_cache,
            "clear_all": clear_all
        }
        json_log_file.write_text(json.dumps(cleanup_log, indent=2))

        # Write to CSV history
        write_csv_log(csv_log_file, csv_exists, timestamp_iso, args.pattern,
                     len(containers_to_remove), len(images_to_remove),
                     clear_cache, "N/A", True, 0, "DRY-RUN")

        print(f"[INFO] Dry-run log saved to: {json_log_file}")
        return 0

    # Check if there's anything to remove
    if not containers_to_remove and not images_to_remove and not clear_cache and not clear_all:
        print("[INFO] Nothing to clean. Use --containers, --images, --cache, or --all")
        print("[INFO] Example: python launcher.py cleanup-docker --pattern supabase --images --containers")
        cleanup_log["summary"] = {"message": "Nothing to clean"}
        json_log_file.write_text(json.dumps(cleanup_log, indent=2))
        return 0

    # Confirmation prompt (unless --force)
    if not args.force:
        print("[WARNING] This will permanently remove the selected Docker resources!")
        print("\nSummary:")
        if containers_to_remove:
            print(f"  - {len(containers_to_remove)} container(s) will be removed")
        if images_to_remove:
            print(f"  - {len(images_to_remove)} image(s) will be removed")
        if clear_cache:
            print(f"  - Build cache will be cleared")
        if clear_all:
            print(f"  - All unused resources will be removed")
        print()

        confirm = input("Continue? (yes/no): ").strip().lower()
        if confirm not in ['yes', 'y']:
            print("[INFO] Cleanup cancelled")
            return 0
        print()

    # Perform cleanup
    print("[INFO] Starting cleanup...\n")
    errors = []

    # Remove containers
    if containers_to_remove:
        print(f"[INFO] Removing {len(containers_to_remove)} container(s)...")
        ok, msg = DockerDiagnostics.remove_containers(containers_to_remove, force=True)
        operation_log = {
            "type": "remove_containers",
            "count": len(containers_to_remove),
            "success": ok,
            "message": msg
        }
        cleanup_log["operations"].append(operation_log)
        if ok:
            print(f"[SUCCESS] {msg}")
        else:
            print(f"[ERROR] {msg}")
            errors.append(f"Container removal: {msg}")
            cleanup_log["errors"].append(f"Container removal: {msg}")
        print()

    # Remove images
    if images_to_remove:
        print(f"[INFO] Removing {len(images_to_remove)} image(s)...")
        ok, msg = DockerDiagnostics.remove_images(images_to_remove, force=True)
        operation_log = {
            "type": "remove_images",
            "count": len(images_to_remove),
            "success": ok,
            "message": msg
        }
        cleanup_log["operations"].append(operation_log)
        if ok:
            print(f"[SUCCESS] {msg}")
        else:
            print(f"[ERROR] {msg}")
            errors.append(f"Image removal: {msg}")
            cleanup_log["errors"].append(f"Image removal: {msg}")
        print()

    # Clear build cache
    if clear_cache:
        print("[INFO] Clearing build cache...")
        ok, msg = DockerDiagnostics.prune_build_cache()
        operation_log = {
            "type": "prune_build_cache",
            "success": ok,
            "message": msg
        }
        cleanup_log["operations"].append(operation_log)
        if ok:
            print(f"[SUCCESS] Build cache cleared")
            if msg.strip():
                print(msg)
        else:
            print(f"[ERROR] {msg}")
            errors.append(f"Cache prune: {msg}")
            cleanup_log["errors"].append(f"Cache prune: {msg}")
        print()

    # Full cleanup
    if clear_all:
        print("[INFO] Removing all unused resources...")
        ok, msg = DockerDiagnostics.cleanup_unused_resources(prune_volumes=False)
        operation_log = {
            "type": "cleanup_all_resources",
            "success": ok,
            "message": msg
        }
        cleanup_log["operations"].append(operation_log)
        if ok:
            print(f"[SUCCESS] Cleanup completed")
            if msg.strip():
                print(msg)
        else:
            print(f"[ERROR] {msg}")
            errors.append(f"Full cleanup: {msg}")
            cleanup_log["errors"].append(f"Full cleanup: {msg}")
        print()

    # Get final space usage
    print("[INFO] Final Docker space usage:")
    final_space = DockerDiagnostics.get_space_summary()
    cleanup_log["final_space"] = final_space

    if final_space:
        for resource_type, data in final_space.items():
            size = data.get('Size', 'unknown')
            reclaimable = data.get('Reclaimable', 'unknown')
            print(f"  {resource_type:12} {size:15} (reclaimable: {reclaimable})")
        print()

    # Calculate summary statistics
    cleanup_log["summary"] = {
        "containers_removed": len(containers_to_remove),
        "images_removed": len(images_to_remove),
        "cache_cleared": clear_cache,
        "total_errors": len(errors),
        "success": len(errors) == 0
    }

    # Calculate space freed (simplified)
    space_freed = "See JSON log"  # Could calculate if needed

    # Write JSON log
    json_log_file.write_text(json.dumps(cleanup_log, indent=2))

    # Write to CSV history
    write_csv_log(csv_log_file, csv_exists, timestamp_iso, args.pattern or "ALL",
                 len(containers_to_remove), len(images_to_remove),
                 clear_cache, space_freed, len(errors) == 0, len(errors), "")

    # Summary
    if errors:
        print(f"\n[WARNING] Cleanup completed with {len(errors)} error(s):")
        for error in errors:
            print(f"  - {error}")
        print(f"\n[INFO] JSON log: {json_log_file}")
        print(f"[INFO] CSV history: {csv_log_file}")
        return 1
    else:
        print("\n[SUCCESS] Docker cleanup completed successfully!")
        print(f"[INFO] JSON log: {json_log_file}")
        print(f"[INFO] CSV history: {csv_log_file}")
        return 0


def main():
    parser = argparse.ArgumentParser(
        description="MCP Docker Deployment Launcher - Standalone Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Commands:
  deploy          Deploy MCP to Docker with full setup
  verify          Verify Docker setup (dry run)
  dryrun          Run validation checks only
  validate        Validate configuration without deploying
  clean           Clean deployment artifacts
  cleanup-docker  Clean up Docker containers, images, and cache (selective or all)

Examples:
  # Windows path with backslashes
  launcher.py deploy dice-roller --path G:\\Coding\\mcpserver\\dice

  # Windows path with forward slashes (recommended)
  launcher.py deploy dice-roller --path G:/Coding/mcpserver/dice

  # Linux/Mac absolute path
  launcher.py deploy dice-roller --path /home/user/projects/dice

  # Relative path (cross-platform)
  launcher.py deploy dice-roller --path ../dice

  # Deploy with API key
  launcher.py deploy dice-roller --path ./dice --api-key YOUR_API_KEY

  # Deploy with multiple secrets
  launcher.py deploy dice-roller --path ./dice --api-key KEY --secrets FOO=bar

  # Verify Docker setup (no deployment)
  launcher.py verify dice-roller --path ./dice

  # Dry run validation
  launcher.py dryrun dice-roller --path ./dice

  # Skip Docker image build
  launcher.py deploy dice-roller --path ./dice --no-build

Docker Cleanup Examples:
  # View Docker space usage (dry-run)
  launcher.py cleanup-docker --dry-run

  # Remove all Supabase containers and images
  launcher.py cleanup-docker --pattern supabase --images --containers

  # Remove specific pattern with force (no confirmation)
  launcher.py cleanup-docker --pattern supabase --images --containers --force

  # Clear Docker build cache only
  launcher.py cleanup-docker --cache

  # Full cleanup - remove all unused resources
  launcher.py cleanup-docker --all

Remote Docker Deployment:
  # Deploy to remote Docker via SSH (MacBook on network)
  launcher.py deploy dice-roller --path ./dice --docker-host ssh://user@macbook.local

  # Deploy to remote Docker via SSH (Linux server)
  launcher.py deploy dice-roller --path ./dice --docker-host ssh://admin@192.168.1.100

  # Deploy to remote Docker via TCP
  launcher.py deploy dice-roller --path ./dice --docker-host tcp://192.168.1.100:2376

  # Verify remote Docker setup
  launcher.py verify dice-roller --path ./dice --docker-host ssh://user@macbook.local

Environment Variables:
  LAUNCHER_FORCE_RECREATE    Force venv recreation (1/true/yes)

Docker Deployment Options:
  --path PATH              Path to MCP directory (REQUIRED)
  --docker-host HOST       Remote Docker host (ssh://user@host, tcp://host:port)
                           Omit for local Docker Desktop
  --api-key VALUE          API key secret
  --db-password VALUE      Database password
  --token VALUE            Authentication token
  --secrets KEY=VALUE      Additional secrets (can specify multiple)
  --no-build               Skip Docker image build

Path Format Notes:
  - Windows: Use forward slashes or escaped backslashes
    - Good: G:/Coding/dice  or  G:\\\\Coding\\\\dice
    - Bad:  G:\\Coding\\dice (will cause errors)
  - Linux/Mac: Use standard Unix paths
    - /home/user/projects/dice
    - ~/projects/dice
    - ../relative/path
  - Relative paths work on all platforms

For more information, see:
  - README.md
        """,
        add_help=True
    )

    parser.add_argument(
        'command',
        choices=['deploy', 'verify', 'dryrun', 'validate', 'clean', 'cleanup-docker'],
        help='Command to execute'
    )

    parser.add_argument(
        'mcp_name',
        nargs='?',
        help='Name of the MCP server (e.g., dice-roller) - not required for cleanup-docker'
    )

    parser.add_argument(
        '--path',
        required=False,
        help='Path to MCP directory (REQUIRED for deploy/verify/clean - supports Windows, Linux, Mac paths)'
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
        help='Remote Docker host (ssh://user@host, tcp://host:port, unix:///path) - omit for local Docker',
        default=None
    )

    # Docker cleanup arguments
    parser.add_argument(
        '--pattern',
        help='Pattern to match containers/images for cleanup (e.g., "supabase")',
        default=None
    )

    parser.add_argument(
        '--images',
        action='store_true',
        help='Remove images matching pattern (used with cleanup-docker)'
    )

    parser.add_argument(
        '--containers',
        action='store_true',
        help='Remove containers matching pattern (used with cleanup-docker)'
    )

    parser.add_argument(
        '--cache',
        action='store_true',
        help='Clear Docker build cache (used with cleanup-docker)'
    )

    parser.add_argument(
        '--all',
        action='store_true',
        help='Remove all unused Docker resources (used with cleanup-docker)'
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Show what would be removed without removing (used with cleanup-docker)'
    )

    parser.add_argument(
        '--force',
        action='store_true',
        help='Skip confirmation prompts (used with cleanup-docker)'
    )

    # Parse args
    args = parser.parse_args()

    # Print header
    print_header()

    # Handle cleanup-docker command separately (doesn't need path/mcp_name)
    if args.command == 'cleanup-docker':
        from launcher.core import DockerDiagnostics
        return handle_docker_cleanup(args)

    # Validate path exists (required for other commands)
    if not args.path:
        print(f"[ERROR] --path is required for '{args.command}' command")
        return 1

    if not args.mcp_name:
        print(f"[ERROR] mcp_name is required for '{args.command}' command")
        return 1

    mcp_path = Path(args.path).resolve()
    if not mcp_path.exists():
        print(f"[ERROR] MCP path does not exist: {mcp_path}")
        print(f"[INFO] Make sure the path is correct and accessible")
        return 1

    if not mcp_path.is_dir():
        print(f"[ERROR] MCP path is not a directory: {mcp_path}")
        return 1

    print(f"[INFO] MCP Directory: {mcp_path}")

    # Validate Docker host format if provided
    if args.docker_host:
        valid, message = validate_docker_host_format(args.docker_host)
        if not valid:
            print(f"[ERROR] {message}")
            print("[INFO] Valid Docker host formats:")
            print("  - ssh://user@hostname  (SSH with user)")
            print("  - ssh://hostname       (SSH with default user)")
            print("  - tcp://hostname:2376  (TCP with TLS)")
            print("  - unix:///path/socket  (Unix socket)")
            print("[INFO] Examples:")
            print("  - ssh://user@macbook.local")
            print("  - tcp://192.168.1.100:2376")
            return 1
        print(f"[INFO] Docker Host: {args.docker_host} (REMOTE)")
    else:
        print("[INFO] Docker Host: Local Docker Desktop")

    # Build arguments for docker launcher
    launcher_args = [args.command, args.mcp_name]
    launcher_args.extend(['--path', str(mcp_path)])

    if args.api_key:
        launcher_args.extend(['--api-key', args.api_key])

    if args.db_password:
        launcher_args.extend(['--db-password', args.db_password])

    if args.token:
        launcher_args.extend(['--token', args.token])

    if args.secrets:
        launcher_args.append('--secrets')
        launcher_args.extend(args.secrets)

    if args.docker_host:
        launcher_args.extend(['--docker-host', args.docker_host])

    if args.no_build:
        launcher_args.append('--no-build')

    # Execute
    returncode = run_docker_launcher(launcher_args)

    return returncode


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n[CANCELLED] Operation cancelled by user")
        sys.exit(130)
    except Exception as e:
        print(f"\n[ERROR] Unexpected error: {e}")
        sys.exit(1)