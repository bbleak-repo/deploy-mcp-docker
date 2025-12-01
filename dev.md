# Developer Documentation

Internal architecture and development guide for deploy-mcp-docker.

## Project Structure

```
deploy-mcp-docker/
├── launcher.py                      # Main entry point for deployments
├── launcher_enhanced.py             # Container management & monitoring
├── deploy-mcp-docker.py             # Core deployment engine
├── requirements.txt                 # Python dependencies (PyYAML)
├── docker_deploy_venv/              # Auto-created isolated venv
│
├── launcher/                        # Python package
│   ├── __init__.py                 # Package init with exports
│   │
│   ├── core/                       # Core utilities
│   │   ├── __init__.py            # Core exports
│   │   ├── venv_manager.py        # Virtual environment management
│   │   ├── docker_manager.py      # Docker operations & monitoring
│   │   ├── remote_docker.py       # Remote Docker via SSH/TCP
│   │   └── colors.py              # Terminal color utilities
│   │
│   └── docker/                     # Docker deployment
│       ├── __init__.py
│       └── docker_deploy_launcher.py  # Docker deployment orchestration
│
├── README.md                        # User-facing documentation
├── INSTALLATION.md                  # Installation guide
├── DOCKER-MANAGEMENT-GUIDE.md      # Advanced management features
├── quickstart.md                    # Quick start guide
└── dev.md                          # This file
```

## File Purposes

### Entry Points

#### `launcher.py`
Main CLI entry point for MCP deployments.

**Purpose:**
- Parse command-line arguments
- Validate MCP path existence
- Route to docker deployment launcher
- Handle UTF-8 encoding on Windows

**Commands:**
- `deploy` - Full deployment with Docker build
- `verify` - Validate Docker/Node.js setup
- `dryrun` - Validation only (alias for verify)

**Flow:**
```
User → launcher.py → docker_deploy_launcher.py → deploy-mcp-docker.py
```

#### `launcher_enhanced.py`
Container management and monitoring CLI.

**Purpose:**
- List, start, stop, restart containers
- View and search logs
- Monitor resource usage (CPU, memory, network)
- Docker diagnostics and cleanup
- Remote Docker setup

**Not yet integrated** with main launcher.py (standalone tool).

#### `deploy-mcp-docker.py`
Core deployment engine. This is the workhorse.

**Purpose:**
- Validate Docker Desktop installation
- Check Node.js version compatibility
- Generate Dockerfile with best practices
- Generate docker-compose.yml
- Create .dockerignore
- Build Docker image
- Generate comprehensive documentation
- Update MCP catalog/registry

**Key Classes:**
- `DockerDesktopValidator` - Environment validation
- `DockerfileGenerator` - Dockerfile creation
- `ComposeGenerator` - docker-compose.yml creation
- `DockerDeployer` - Main orchestration

### Launcher Package

#### `launcher/core/venv_manager.py`
Virtual environment lifecycle management.

**Purpose:**
- Create isolated Python venvs
- Install dependencies (PyYAML)
- Detect platform (Windows vs Unix)
- Handle venv recreation via environment variable
- Provide venv paths for script execution

**Key Functions:**
- `setup_venv()` - Create/validate venv
- `get_venv_python()` - Get Python interpreter path
- `install_dependencies()` - Install from requirements.txt

#### `launcher/core/docker_manager.py`
Docker operations and container management.

**Purpose:**
- List containers with filtering
- Start/stop/restart containers
- Stream logs with optional filtering
- Monitor resource usage (stats)
- Check Docker health
- Cleanup unused resources

**Used by:** launcher_enhanced.py

#### `launcher/core/remote_docker.py`
Remote Docker connectivity via SSH or TCP.

**Purpose:**
- Validate Docker host format (ssh://, tcp://, unix://)
- Test remote connections
- Generate SSH tunnel commands
- Configure DOCKER_HOST environment

**Formats Supported:**
- `ssh://user@host`
- `tcp://host:2376`
- `unix:///var/run/docker.sock`

#### `launcher/core/colors.py`
Terminal output formatting utilities.

**Purpose:**
- ANSI color codes for output
- Consistent styling across tools

#### `launcher/docker/docker_deploy_launcher.py`
Docker deployment orchestration.

**Purpose:**
- Create/manage deployment venv
- Execute deploy-mcp-docker.py in isolated environment
- Pass arguments to core deployment script
- Handle working directory switching

**Flow:**
1. Setup venv in deploy-mcp-docker/ directory
2. Install PyYAML
3. Change to MCP directory (--path)
4. Execute deploy-mcp-docker.py with arguments

## Architecture Principles

### 1. Separation of Concerns

- **launcher.py** - User interface & argument parsing
- **docker_deploy_launcher.py** - Environment setup
- **deploy-mcp-docker.py** - Core deployment logic

### 2. Isolated Dependencies

All Python dependencies installed in `docker_deploy_venv/`:
- Prevents system contamination
- Ensures consistent environment
- Easy cleanup (delete directory)

### 3. External Operation

Tool operates on **external** MCP directories:
- Tool directory: `/path/to/deploy-mcp-docker/`
- MCP directory: `/any/path/to/mcp/` (via --path)
- Generated files go in MCP directory, not tool directory

### 4. Cross-Platform Support

- Path normalization for Windows/Linux/macOS
- UTF-8 encoding handling
- Platform detection for venv paths

## Execution Flow

### Deployment Flow

```
1. User runs: launcher.py deploy dice --path /path/to/dice

2. launcher.py:
   - Validates --path exists
   - Routes to docker_deploy_launcher.py

3. docker_deploy_launcher.py:
   - Creates venv in deploy-mcp-docker/docker_deploy_venv/
   - Installs PyYAML
   - Changes to /path/to/dice
   - Executes: venv/bin/python deploy-mcp-docker.py deploy dice

4. deploy-mcp-docker.py:
   - Validates Docker installed & running
   - Checks Node.js 18+
   - Validates package.json
   - Generates Dockerfile in /path/to/dice/docker/
   - Generates docker-compose.yml
   - Builds image: docker build
   - Creates documentation in /path/to/dice/docs/docker/
   - Updates catalog in /path/to/dice/catalog/

5. Exits with success/failure code
```

### Verification Flow

```
1. User runs: launcher.py verify dice --path /path/to/dice

2-3. Same as deployment (launcher → docker_deploy_launcher)

4. deploy-mcp-docker.py verify:
   - Checks Docker installed
   - Checks Docker running
   - Checks Node.js version
   - Reports status
   - Does NOT generate files or build

5. Exits with status report
```

## Key Design Decisions

### Why Isolated Venv?

**Problem:** Don't want to require users to install PyYAML globally or activate venvs.

**Solution:** Auto-create venv in tool directory, install dependencies automatically.

**Benefits:**
- Zero user setup
- No system contamination
- Consistent environment

### Why Separate launcher.py and deploy-mcp-docker.py?

**Problem:** Need to install dependencies before importing them (PyYAML).

**Solution:** launcher.py has no dependencies, sets up venv, then runs deploy-mcp-docker.py.

**Benefits:**
- launcher.py can run without any dependencies
- deploy-mcp-docker.py can safely import PyYAML
- Clean separation of concerns

### Why --path Parameter?

**Problem:** Tool needs to operate on external MCP directories.

**Solution:** Require --path for all operations, never assume current directory.

**Benefits:**
- Explicit about what's being deployed
- Tool can live anywhere
- Clear separation between tool and target

## Development Workflow

### Adding New Features

1. **Core functionality** → Add to `deploy-mcp-docker.py`
2. **Docker operations** → Add to `launcher/core/docker_manager.py`
3. **Remote Docker** → Add to `launcher/core/remote_docker.py`
4. **CLI commands** → Add to `launcher.py` or `launcher_enhanced.py`

### Testing Changes

```bash
# Test deployment
python launcher.py verify test-mcp --path /path/to/test/mcp
python launcher.py deploy test-mcp --path /path/to/test/mcp

# Test with fresh venv
export LAUNCHER_FORCE_RECREATE=1
python launcher.py deploy test-mcp --path /path/to/test/mcp

# Test management
python launcher_enhanced.py list
python launcher_enhanced.py logs test-mcp
```

### Adding Dependencies

1. Add to `requirements.txt`
2. Force venv recreation for testing
3. Update documentation

### Platform Testing

Test on all platforms:
- Windows (forward slashes, backslashes)
- Linux (absolute, relative paths)
- macOS (home directory expansion)

## Common Development Tasks

### Add New CLI Command

Edit `launcher.py`:
```python
# In argument parser
subparsers.add_parser('newcmd', help='New command')

# In main()
if args.action == 'newcmd':
    # Handle new command
```

### Add Docker Operation

Edit `launcher/core/docker_manager.py`:
```python
class DockerManager:
    def new_operation(self, container_name: str):
        """New Docker operation"""
        # Implementation
```

Then use in `launcher_enhanced.py`:
```python
from launcher.core.docker_manager import DockerManager

manager = DockerManager()
manager.new_operation(args.container)
```

### Modify Dockerfile Generation

Edit `deploy-mcp-docker.py`:
```python
class DockerfileGenerator:
    def generate_dockerfile(self, ...):
        # Modify Dockerfile content
```

### Add Remote Docker Protocol

Edit `launcher/core/remote_docker.py`:
```python
def validate_docker_host_format(host: str):
    # Add new protocol handling
```

## Error Handling Strategy

### Validation Errors
- Fail fast with clear error messages
- Exit code 1
- Guide user to solution

### Docker Errors
- Catch subprocess errors
- Display Docker output
- Suggest common fixes

### Path Errors
- Normalize paths early
- Validate existence
- Show absolute path in errors

## Future Enhancements

### Potential Features
- [ ] Integrate launcher_enhanced.py into main launcher.py
- [ ] Support for docker-compose profiles
- [ ] Multi-stage Dockerfile optimization
- [ ] Docker layer caching strategies
- [ ] Kubernetes deployment option
- [ ] CI/CD pipeline templates
- [ ] Health check configuration
- [ ] Auto-restart policies
- [ ] Volume management
- [ ] Network configuration
- [ ] Multi-container MCP deployments

### Architecture Improvements
- [ ] Plugin system for custom generators
- [ ] Configuration file support (.mcp-deploy.yml)
- [ ] Template system for Dockerfiles
- [ ] Hooks for pre/post deployment
- [ ] Rollback mechanism
- [ ] Version management

## Troubleshooting Development Issues

### Import Errors
- Check venv is activated or using venv Python
- Verify requirements.txt installed
- Try `LAUNCHER_FORCE_RECREATE=1`

### Path Issues
- Print normalized paths for debugging
- Test with absolute paths first
- Check platform-specific path handling

### Docker Build Fails
- Check generated Dockerfile syntax
- Verify Node.js version in base image
- Test Docker build manually in MCP directory

## Code Style

- Python 3.7+ compatibility
- Type hints where helpful
- Docstrings for all classes/functions
- Clear variable names
- Error messages guide user to solution

## Contributing

When making changes:
1. Test on all platforms if possible
2. Update relevant documentation
3. Maintain backward compatibility
4. Follow existing code style
5. Add error handling with clear messages
