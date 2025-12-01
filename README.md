# MCP Docker Deployment Tool

**Standalone, cross-platform Docker deployment tool for MCP servers**

## Overview

This is a standalone deployment tool that can deploy ANY MCP server to Docker Desktop. It's completely independent of any specific MCP project and uses isolated virtual environments to avoid system contamination.

## Key Features

### Deployment (launcher.py)
✅ **Platform-Independent** - Works on Windows, Linux, and macOS
✅ **MCP-Agnostic** - Deploy any MCP via `--path` parameter
✅ **Remote Docker Support** - Deploy to remote Docker via SSH or TCP
✅ **Isolated Dependencies** - Uses dedicated venvs
✅ **Path Flexibility** - Supports absolute and relative paths
✅ **Cross-Platform Paths** - Handles Windows backslashes, forward slashes, and Unix paths
✅ **Zero System Contamination** - All dependencies in project venv

### Management (launcher_enhanced.py) - NEW!
✅ **Container Monitoring** - List, start, stop, restart MCP containers
✅ **Log Viewing** - Stream and search container logs
✅ **Resource Monitoring** - CPU, memory, network usage stats
✅ **Docker Diagnostics** - System health checks and disk usage
✅ **Remote Setup** - SSH-based remote Docker configuration
✅ **Transport Configuration** - stdio, SSE, HTTP transport options
✅ **Cleanup Utilities** - Remove unused Docker resources


## Swiss Army Knife Edition

This tool has evolved into a comprehensive Docker management system:

- **launcher.py** - Deploy MCPs to Docker (local & remote)
- **launcher_enhanced.py** - Monitor, manage, and troubleshoot containers

See [DOCKER-MANAGEMENT-GUIDE.md](DOCKER-MANAGEMENT-GUIDE.md) for complete management features.

## Quick Start

### Installation

```bash
# Clone or copy this directory
cd G:/Coding/deploy-mcp-docker

# No installation needed! Dependencies auto-installed on first run
```

### Basic Usage

```bash
# Windows - Deploy dice roller MCP
python launcher.py deploy dice-roller --path G:/Coding/mcpserver/dice

# Linux/Mac - Deploy dice roller MCP
python launcher.py deploy dice-roller --path /home/user/projects/dice

# Relative path (cross-platform)
python launcher.py deploy dice-roller --path ../dice
```

## Usage Examples

### Windows Paths

```bash
# Forward slashes (recommended)
python launcher.py deploy dice-roller --path G:/Coding/mcpserver/dice

# Backslashes (must be escaped in shell)
python launcher.py deploy dice-roller --path "G:\\Coding\\mcpserver\\dice"

# Relative path
python launcher.py deploy dice-roller --path ../mcpserver/dice
```

### Linux/Mac Paths

```bash
# Absolute path
python launcher.py deploy dice-roller --path /home/user/projects/dice

# Home directory expansion
python launcher.py deploy dice-roller --path ~/projects/dice

# Relative path
python launcher.py deploy dice-roller --path ../dice
```

### Commands

```bash
# Deploy MCP to Docker
python launcher.py deploy dice-roller --path <mcp_dir>

# Verify Docker setup (dry run)
python launcher.py verify dice-roller --path <mcp_dir>

# Validation only
python launcher.py dryrun dice-roller --path <mcp_dir>

# Deploy with secrets
python launcher.py deploy dice-roller --path <mcp_dir> \
  --api-key YOUR_KEY \
  --secrets FOO=bar BAZ=qux

# Skip Docker build
python launcher.py deploy dice-roller --path <mcp_dir> --no-build
```

## How It Works

### Architecture

```
deploy-mcp-docker/                # Standalone tool directory
├── launcher.py                   # Main entry point
├── deploy-mcp-docker.py          # Core deployment script
├── requirements.txt              # Python dependencies (PyYAML)
├── docker_deploy_venv/           # Isolated venv (auto-created)
└── launcher/
    ├── core/
    │   ├── venv_manager.py       # Virtual environment management
    │   └── colors.py             # Terminal output utilities
    └── docker/
        └── docker_deploy_launcher.py  # Docker deployment logic
```

### Process Flow

1. **launcher.py** validates MCP path and routes to docker launcher
2. **docker_deploy_launcher.py** creates isolated venv in `deploy-mcp-docker/`
3. **VenvManager** installs PyYAML in venv (no system contamination)
4. **deploy-mcp-docker.py** runs in venv, operates on external MCP directory
5. Docker files are generated **in the MCP directory**, not in deploy-mcp-docker/

### Key Design Principles

- **Standalone Tool** - Lives in its own directory
- **External Operation** - Works on MCP projects via `--path`
- **Isolated Dependencies** - Venv created in tool directory
- **No System Pollution** - All dependencies in project venv
- **Cross-Platform** - Path normalization for Windows/Linux/Mac

## Platform-Specific Notes

### Windows

**Path Formats:**
- Forward slashes: `G:/Coding/dice` ✅ Recommended
- Escaped backslashes: `"G:\\Coding\\dice"` ✅ Works
- Raw backslashes: `G:\Coding\dice` ❌ Will fail in shell

**Console Encoding:**
- Tool automatically sets UTF-8 encoding
- Fallback to ASCII-only headers if UTF-8 fails

### Linux/Mac

**Path Formats:**
- Absolute: `/home/user/projects/dice` ✅
- Home expansion: `~/projects/dice` ✅
- Relative: `../dice` ✅

**Permissions:**
```bash
# Make launcher executable (optional)
chmod +x launcher.py

# Run directly
./launcher.py deploy dice-roller --path ~/projects/dice
```

## Environment Variables

| Variable | Description | Values |
|----------|-------------|--------|
| `LAUNCHER_FORCE_RECREATE` | Force venv recreation | `1`, `true`, `yes` |

```bash
# Force venv recreation
export LAUNCHER_FORCE_RECREATE=1
python launcher.py deploy dice-roller --path ./dice

# Windows
set LAUNCHER_FORCE_RECREATE=1
python launcher.py deploy dice-roller --path ./dice
```

## Docker Cleanup

The `cleanup-docker` command provides selective and comprehensive Docker resource cleanup with full audit logging.

### Features

- **Selective Cleanup**: Remove containers/images by name pattern
- **Build Cache Management**: Clear Docker build cache
- **Dual Logging**: JSON (SIEM-ready) + CSV (human-readable history)
- **Safety Features**: Dry-run mode, confirmations, before/after analysis
- **OS-Agnostic**: Works on Windows, macOS, and Linux

### Usage

```bash
# View current Docker space (dry-run)
python launcher.py cleanup-docker --dry-run

# Remove all Supabase resources
python launcher.py cleanup-docker --pattern supabase --images --containers

# Remove Supabase + clear cache (with confirmation)
python launcher.py cleanup-docker --pattern supabase --images --cache

# Force removal without confirmation
python launcher.py cleanup-docker --pattern supabase --images --containers --cache --force

# Clear only build cache
python launcher.py cleanup-docker --cache

# Full cleanup (all unused resources)
python launcher.py cleanup-docker --all
```

### Options

| Option | Description |
|--------|-------------|
| `--pattern PATTERN` | Match pattern for containers/images (e.g., "supabase") |
| `--containers` | Remove containers matching pattern |
| `--images` | Remove images matching pattern |
| `--cache` | Clear Docker build cache |
| `--all` | Remove all unused Docker resources |
| `--dry-run` | Show what would be removed without removing |
| `--force` | Skip confirmation prompts |

### Logging

Every cleanup operation creates two logs:

1. **JSON Log** (`logs/docker_cleanup_TIMESTAMP.json`):
   - Detailed operation log
   - SIEM-ready format
   - Includes before/after space usage
   - Full resource details (IDs, names, sizes)

2. **CSV History** (`logs/docker_cleanup_history.csv`):
   - Cumulative audit trail
   - Excel/Sheets compatible
   - Easy grep/filtering
   - Columns: Timestamp, Pattern, Containers_Removed, Images_Removed, Cache_Cleared, Success, Error_Count

### Examples

```bash
# Example 1: Check what would be removed (dry-run)
python launcher.py cleanup-docker --pattern supabase --images --containers --dry-run

# Example 2: Remove old project containers/images
python launcher.py cleanup-docker --pattern old-project --images --containers --force

# Example 3: Weekly maintenance - clear cache only
python launcher.py cleanup-docker --cache --force

# Example 4: Major cleanup - remove all unused resources
python launcher.py cleanup-docker --all
```

### Real-World Example

```bash
python launcher.py cleanup-docker --pattern supabase --images --cache --force
```

**Output:**
```
[INFO] Current Docker space usage:
  Images       16.24GB (reclaimable: 12.03GB)
  Build Cache  1.947GB (reclaimable: 1.947GB)

[INFO] Found 5 image(s):
  - supabase/postgres:15.8.1.060 (2.92GB)
  - supabase/supavisor:2.5.7 (1.33GB)
  ...

[SUCCESS] Removed 5 image(s)
[SUCCESS] Build cache cleared

[INFO] Final Docker space usage:
  Images       7.311GB (reclaimable: 3.099GB)
  Build Cache  0B (reclaimable: 0B)

[INFO] JSON log: logs/docker_cleanup_20251123_111552.json
[INFO] CSV history: logs/docker_cleanup_history.csv
```

**Result:** ~10.9GB freed

---

## Commands Reference

### deploy

Deploy MCP to Docker with full setup.

```bash
python launcher.py deploy <mcp_name> --path <mcp_dir> [options]
```

**What it does:**
- Validates Docker Desktop setup
- Generates Dockerfile and docker-compose.yml **in MCP directory**
- Builds Docker image
- Updates MCP registry
- Creates documentation

### verify

Verify Docker setup without deploying.

```bash
python launcher.py verify <mcp_name> --path <mcp_dir>
```

**What it does:**
- Checks Docker installed and running
- Checks Docker Compose available
- Checks Node.js 18+ installed
- Reports system status

### dryrun

Run all validation checks.

```bash
python launcher.py dryrun <mcp_name> --path <mcp_dir>
```

Same as `verify` - runs validation checks only.

## Options

| Option | Description | Example |
|--------|-------------|---------|
| `--path PATH` | MCP directory (REQUIRED) | `--path G:/Coding/dice` |
| `--api-key VALUE` | API key secret | `--api-key sk-abc123` |
| `--db-password VALUE` | Database password | `--db-password secret` |
| `--token VALUE` | Authentication token | `--token bearer-xyz` |
| `--secrets KEY=VALUE` | Additional secrets | `--secrets FOO=bar` |
| `--no-build` | Skip Docker image build | `--no-build` |

## Real-World Examples

### Example 1: Deploy Dice Roller (Windows)

```bash
cd G:/Coding/deploy-mcp-docker
python launcher.py deploy dice-roller --path G:/Coding/mcpserver/dice
```

**Output:**
```
================================================================

          MCP DOCKER DEPLOYMENT LAUNCHER

       Standalone Docker Deployment Tool for MCPs

================================================================

[INFO] MCP Directory: G:\Coding\mcpserver\dice

============================================================
  Docker Deployment - DEPLOY
============================================================

[INFO] Setting up virtual environment...
[INFO] Virtual environment already exists: G:\Coding\deploy-mcp-docker\docker_deploy_venv
[SUCCESS] Virtual environment ready
[INFO] Executing deployment: deploy
[INFO] Working directory: G:\Coding\mcpserver\dice

[Deployment process runs...]

[SUCCESS] Deploy completed successfully
```

### Example 2: Deploy with Secrets (Linux)

```bash
cd /opt/deploy-mcp-docker
python launcher.py deploy weather-api --path ~/projects/weather-mcp \
  --api-key WEATHER_API_KEY \
  --secrets LOCATION=SF UNITS=metric
```

### Example 3: Verify Setup (Mac)

```bash
cd ~/tools/deploy-mcp-docker
python launcher.py verify dice-roller --path ../projects/dice
```

## Troubleshooting

### Path Not Found

```
[ERROR] MCP path does not exist: /path/to/mcp
```

**Solution:** Check path is correct and accessible
```bash
# Windows
dir G:\Coding\mcpserver\dice

# Linux/Mac
ls -la /path/to/mcp
```

### Permission Denied (Linux/Mac)

```bash
# Make launcher executable
chmod +x launcher.py

# Or run with python explicitly
python launcher.py deploy dice-roller --path ./dice
```

### Venv Creation Failed

```
[ERROR] Failed to setup virtual environment
```

**Solution:** Check Python version and permissions
```bash
# Check Python version (3.7+ required)
python --version

# Force recreate venv
export LAUNCHER_FORCE_RECREATE=1
python launcher.py deploy dice-roller --path ./dice
```

### Docker Not Found

```
[ERROR] Docker not installed or not in PATH
```

**Solution:** Install Docker Desktop
- Windows/Mac: https://www.docker.com/products/docker-desktop/
- Linux: Use package manager (apt, yum, etc.)

## Requirements

- **Python 3.7+**
- **Docker Desktop 4.0+** (running)
- **Node.js 18+** (in MCP project)
- **PyYAML** (auto-installed)

## File Structure After First Run

```
deploy-mcp-docker/
├── launcher.py                   # Main entry point
├── deploy-mcp-docker.py          # Core deployment script
├── requirements.txt              # PyYAML dependency
├── docker_deploy_venv/           # Auto-created venv
│   ├── bin/                      # Linux/Mac executables
│   ├── Scripts/                  # Windows executables
│   └── lib/                      # Installed packages
└── launcher/
    ├── __init__.py
    ├── core/
    │   ├── __init__.py
    │   ├── venv_manager.py
    │   └── colors.py
    └── docker/
        ├── __init__.py
        └── docker_deploy_launcher.py

MCP Project (external, operated on via --path):
dice/
├── docker/                       # Created by deployment
│   ├── Dockerfile
│   ├── docker-compose.yml
│   └── .dockerignore
├── docs/docker/                  # Generated documentation
│   ├── DOCKER-README.md
│   ├── DOCKER-QUICKSTART.md
│   └── ...
└── catalog/                      # Generated catalog
    └── catalog.json
```

## Best Practices

### 1. Use Forward Slashes (Cross-Platform)

```bash
# Good (works everywhere)
python launcher.py deploy mcp --path G:/projects/mcp

# Also good (Linux/Mac)
python launcher.py deploy mcp --path /home/user/projects/mcp

# Avoid (Windows shell issues)
python launcher.py deploy mcp --path G:\projects\mcp
```

### 2. Use Relative Paths for Portability

```bash
# Portable across machines
python launcher.py deploy dice --path ../dice

# Machine-specific
python launcher.py deploy dice --path G:/Coding/mcpserver/dice
```

### 3. Verify Before Deploy

```bash
# Always check setup first
python launcher.py verify dice --path ./dice

# Then deploy
python launcher.py deploy dice --path ./dice
```

### 4. Use Environment Files for Secrets

```bash
# Create .env (DON'T commit to git!)
cat > .env << EOF
API_KEY=your-key-here
DB_PASSWORD=secret
EOF

# Load and deploy
source .env  # Linux/Mac
# or
set -a && source .env && set +a

python launcher.py deploy dice --path ./dice --api-key $API_KEY
```

## FAQ

**Q: Can I deploy multiple MCPs?**

Yes! The tool is standalone and can deploy any MCP:
```bash
python launcher.py deploy dice-roller --path /path/to/dice
python launcher.py deploy weather-api --path /path/to/weather
python launcher.py deploy custom-mcp --path /path/to/custom
```

**Q: Where is the venv created?**

In the `deploy-mcp-docker/` directory (the tool directory), NOT in your MCP projects.

**Q: Where are Docker files created?**

In the MCP directory specified by `--path`. The tool operates on external directories.

**Q: Do I need to install PyYAML myself?**

No! It's auto-installed in the isolated venv on first run.

**Q: Can I use this tool from anywhere?**

Yes! Just provide the full path to your MCP:
```bash
python /opt/deploy-mcp-docker/launcher.py deploy dice --path ~/projects/dice
```

**Q: Does this work on Windows, Linux, and Mac?**

Yes! The tool normalizes paths and handles platform differences automatically.

## Support

For issues or questions:
1. Check this README
2. Run with `--help` for command-specific help
3. Try `verify` command to check setup

## License

MIT

---

**Standalone MCP Docker Deployment Tool** - Deploy any MCP, anywhere, on any platform.