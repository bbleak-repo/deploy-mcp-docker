# Installation and Setup

## Quick Install

**No installation needed!** The tool automatically manages its own dependencies.

## Directory Structure

```
G:/Coding/deploy-mcp-docker/          # Standalone tool (this directory)
├── launcher.py                        # Main entry point
├── deploy-mcp-docker.py               # Core deployment script
├── requirements.txt                   # Dependencies (auto-installed)
├── README.md                          # Full documentation
└── launcher/                          # Launcher system
    ├── core/                          # Core utilities
    └── docker/                        # Docker deployment logic
```

## First Run

The tool automatically creates an isolated virtual environment on first run:

```bash
cd G:/Coding/deploy-mcp-docker
python launcher.py verify dice-roller --path ../mcpserver/dice
```

This will:
1. Create `docker_deploy_venv/` directory
2. Install PyYAML in the venv
3. Run validation checks

## Usage

### Windows

```bash
# Forward slashes (recommended)
python launcher.py deploy dice-roller --path G:/Coding/mcpserver/dice

# Backslashes (must escape)
python launcher.py deploy dice-roller --path "G:\\Coding\\mcpserver\\dice"

# Relative path
python launcher.py deploy dice-roller --path ../mcpserver/dice
```

### Linux/Mac

```bash
# Absolute path
python launcher.py deploy dice-roller --path /home/user/projects/dice

# Home directory
python launcher.py deploy dice-roller --path ~/projects/dice

# Relative path
python launcher.py deploy dice-roller --path ../dice
```

## Commands

| Command | Description |
|---------|-------------|
| `deploy` | Full Docker deployment |
| `verify` | Verify Docker setup (dry run) |
| `dryrun` | Validation checks only |
| `validate` | Configuration validation |
| `clean` | Clean deployment artifacts |

## Environment Variables

```bash
# Force venv recreation
export LAUNCHER_FORCE_RECREATE=1

# Windows
set LAUNCHER_FORCE_RECREATE=1
```

## Requirements

- **Python 3.7+**
- **Docker Desktop 4.0+**
- **Node.js 18+** (in MCP project)

## Troubleshooting

### Permission Errors (Linux/Mac)

```bash
chmod +x launcher.py
./launcher.py deploy dice-roller --path ~/projects/dice
```

### Path Not Found

```bash
# Check path exists
ls -la /path/to/mcp  # Linux/Mac
dir G:\path\to\mcp   # Windows
```

### Venv Issues

```bash
# Force recreate
export LAUNCHER_FORCE_RECREATE=1
python launcher.py verify dice --path ./dice
```

## Next Steps

1. Read [README.md](README.md) for comprehensive documentation
2. Run `python launcher.py --help` for command help
3. Test with `verify` command before deploying

Happy deploying!