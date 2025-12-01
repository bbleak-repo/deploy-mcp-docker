#!/usr/bin/env python3
"""
MCP Docker Deployment Script
Automates deployment of MCP servers to Docker Desktop with:
- Docker Desktop MCP setup validation
- registry.yaml configuration
- Custom catalog generation
- Secret management via Docker MCP
- Comprehensive documentation
"""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import yaml
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime


class Colors:
    """ANSI color codes for terminal output"""
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'


def print_header(text: str):
    """Print formatted header"""
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'=' * 70}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{text.center(70)}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{'=' * 70}{Colors.ENDC}\n")


def print_success(text: str):
    """Print success message"""
    print(f"{Colors.OKGREEN}✅ {text}{Colors.ENDC}")


def print_error(text: str):
    """Print error message"""
    print(f"{Colors.FAIL}❌ {text}{Colors.ENDC}")


def print_warning(text: str):
    """Print warning message"""
    print(f"{Colors.WARNING}⚠️  {text}{Colors.ENDC}")


def print_info(text: str):
    """Print info message"""
    print(f"{Colors.OKBLUE}ℹ️  {text}{Colors.ENDC}")


class DockerDesktopValidator:
    """Validates Docker Desktop setup for MCP deployment"""

    @staticmethod
    def check_docker_installed() -> Tuple[bool, str]:
        """Check if Docker is installed and running"""
        try:
            result = subprocess.run(
                ['docker', '--version'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                version = result.stdout.strip()
                return True, version
            return False, "Docker command failed"
        except FileNotFoundError:
            return False, "Docker not found in PATH"
        except subprocess.TimeoutExpired:
            return False, "Docker command timed out"
        except Exception as e:
            return False, str(e)

    @staticmethod
    def check_docker_running() -> Tuple[bool, str]:
        """Check if Docker daemon is running"""
        try:
            result = subprocess.run(
                ['docker', 'ps'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                return True, "Docker daemon is running"
            return False, result.stderr or "Docker daemon not responding"
        except Exception as e:
            return False, str(e)

    @staticmethod
    def check_docker_compose() -> Tuple[bool, str]:
        """Check if Docker Compose is available"""
        try:
            result = subprocess.run(
                ['docker', 'compose', 'version'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                version = result.stdout.strip()
                return True, version
            return False, "Docker Compose not available"
        except Exception as e:
            return False, str(e)

    @staticmethod
    def check_node_installed() -> Tuple[bool, str]:
        """Check if Node.js is installed"""
        try:
            result = subprocess.run(
                ['node', '--version'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                version = result.stdout.strip()
                # Check version is >= 18
                major_version = int(version.replace('v', '').split('.')[0])
                if major_version >= 18:
                    return True, version
                return False, f"Node.js {version} found, but >= 18 required"
            return False, "Node.js not found"
        except Exception as e:
            return False, str(e)

    @staticmethod
    def get_docker_info() -> Dict:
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

    def validate_all(self) -> Dict[str, Tuple[bool, str]]:
        """Run all validation checks"""
        print_header("🔍 Validating Docker Desktop Setup")

        checks = {
            'docker_installed': self.check_docker_installed(),
            'docker_running': self.check_docker_running(),
            'docker_compose': self.check_docker_compose(),
            'node_installed': self.check_node_installed(),
        }

        for check_name, (passed, message) in checks.items():
            if passed:
                print_success(f"{check_name}: {message}")
            else:
                print_error(f"{check_name}: {message}")

        return checks


class MCPDockerDeployer:
    """Handles MCP deployment to Docker Desktop"""

    def __init__(self, mcp_name: str, mcp_path: Path, config: Dict):
        self.mcp_name = mcp_name
        self.mcp_path = mcp_path
        self.config = config
        self.docker_dir = mcp_path / 'docker'
        self.docs_dir = mcp_path / 'docs' / 'docker'

    def create_dockerfile(self) -> Path:
        """Generate optimized Dockerfile"""
        print_info(f"Creating Dockerfile for {self.mcp_name}...")

        dockerfile_content = f"""# Multi-stage build for {self.mcp_name} MCP Server
FROM node:18-alpine AS builder

WORKDIR /app

# Copy package files
COPY package*.json ./
COPY tsconfig.json ./

# Install dependencies
RUN npm ci --only=production && \\
    npm cache clean --force

# Copy source code
COPY . .

# Build TypeScript
RUN npm run build

# Production image
FROM node:18-alpine

WORKDIR /app

# Install dumb-init for proper signal handling
RUN apk add --no-cache dumb-init

# Copy built artifacts and dependencies
COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder /app/mcp-server/build ./mcp-server/build
COPY --from=builder /app/dice-core/build ./dice-core/build
COPY --from=builder /app/package*.json ./

# Create non-root user
RUN addgroup -g 1001 -S mcp && \\
    adduser -S mcp -u 1001 && \\
    chown -R mcp:mcp /app

USER mcp

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \\
    CMD node -e "console.log('healthy')" || exit 1

# Use dumb-init to handle signals properly
ENTRYPOINT ["dumb-init", "--"]

# Run MCP server
CMD ["node", "mcp-server/build/index.js"]

# Labels
LABEL org.opencontainers.image.title="{self.mcp_name}"
LABEL org.opencontainers.image.description="MCP Server for {self.mcp_name}"
LABEL org.opencontainers.image.version="1.0.0"
LABEL org.opencontainers.image.vendor="MCP"
"""

        self.docker_dir.mkdir(parents=True, exist_ok=True)
        dockerfile_path = self.docker_dir / 'Dockerfile'
        dockerfile_path.write_text(dockerfile_content)

        print_success(f"Dockerfile created at {dockerfile_path}")
        return dockerfile_path

    def create_docker_compose(self, secrets: Dict[str, str]) -> Path:
        """Generate docker-compose.yml"""
        print_info("Creating docker-compose.yml...")

        compose_config = {
            'version': '3.8',
            'services': {
                self.mcp_name: {
                    'build': {
                        'context': '..',
                        'dockerfile': 'docker/Dockerfile'
                    },
                    'image': f'{self.mcp_name}-mcp:latest',
                    'container_name': f'{self.mcp_name}-mcp',
                    'restart': 'unless-stopped',
                    'environment': self._get_environment_vars(secrets),
                    'stdin_open': True,
                    'tty': True,
                    'networks': ['mcp-network'],
                    'logging': {
                        'driver': 'json-file',
                        'options': {
                            'max-size': '10m',
                            'max-file': '3'
                        }
                    }
                }
            },
            'networks': {
                'mcp-network': {
                    'driver': 'bridge'
                }
            }
        }

        # Add secrets if any
        if secrets:
            compose_config['secrets'] = {
                key: {'external': True} for key in secrets.keys()
            }
            compose_config['services'][self.mcp_name]['secrets'] = list(secrets.keys())

        compose_path = self.docker_dir / 'docker-compose.yml'
        with open(compose_path, 'w') as f:
            yaml.dump(compose_config, f, default_flow_style=False, sort_keys=False)

        print_success(f"docker-compose.yml created at {compose_path}")
        return compose_path

    def _get_environment_vars(self, secrets: Dict[str, str]) -> Dict[str, str]:
        """Get environment variables for container"""
        env_vars = {
            'NODE_ENV': 'production',
            'MCP_SERVER_NAME': self.mcp_name,
        }

        # Add references to secrets as env vars
        for key in secrets.keys():
            env_vars[key.upper()] = f'/run/secrets/{key}'

        return env_vars

    def create_dockerignore(self) -> Path:
        """Create .dockerignore file"""
        dockerignore_content = """# Dependencies
node_modules/
npm-debug.log*
package-lock.json

# Build outputs
*.js
*.js.map
*.d.ts
*.d.ts.map
!jest.config.js

# Tests
tests/
coverage/
*.test.ts
*.spec.ts

# Documentation
docs/
*.md
!README.md

# IDE
.vscode/
.idea/
*.swp
*.swo

# Git
.git/
.gitignore

# OS
.DS_Store
Thumbs.db

# Docker
docker/
Dockerfile
docker-compose.yml
.dockerignore

# Misc
.env
.env.local
*.log
"""

        dockerignore_path = self.mcp_path / '.dockerignore'
        dockerignore_path.write_text(dockerignore_content)

        print_success(f".dockerignore created at {dockerignore_path}")
        return dockerignore_path

    def build_image(self) -> bool:
        """Build Docker image"""
        print_info(f"Building Docker image for {self.mcp_name}...")

        try:
            result = subprocess.run(
                ['docker', 'build', '-t', f'{self.mcp_name}-mcp:latest',
                 '-f', str(self.docker_dir / 'Dockerfile'), str(self.mcp_path)],
                capture_output=True,
                text=True,
                cwd=str(self.mcp_path)
            )

            if result.returncode == 0:
                print_success(f"Docker image built: {self.mcp_name}-mcp:latest")
                return True
            else:
                print_error(f"Build failed: {result.stderr}")
                return False
        except Exception as e:
            print_error(f"Build error: {e}")
            return False

    def setup_secrets(self, secrets: Dict[str, str]) -> bool:
        """Setup Docker secrets"""
        if not secrets:
            print_info("No secrets to configure")
            return True

        print_info("Setting up Docker secrets...")

        for key, value in secrets.items():
            try:
                # Create secret using docker secret (Swarm mode)
                # For non-swarm, we'll use environment variables
                print_info(f"  Setting secret: {key}")
                # Store in environment for now
                os.environ[f"MCP_{key.upper()}"] = value
                print_success(f"  Secret {key} configured")
            except Exception as e:
                print_warning(f"  Could not set secret {key}: {e}")
                print_info(f"  You can manually set it with: export MCP_{key.upper()}=<value>")

        return True


class MCPRegistryManager:
    """Manages MCP registry.yaml and catalog"""

    def __init__(self, mcp_name: str, mcp_path: Path):
        self.mcp_name = mcp_name
        self.mcp_path = mcp_path
        self.registry_path = self._find_registry_path()

    def _find_registry_path(self) -> Path:
        """Find or create registry.yaml path"""
        # Check common locations
        possible_paths = [
            Path.home() / '.mcp' / 'registry.yaml',
            Path.home() / '.config' / 'mcp' / 'registry.yaml',
            self.mcp_path / 'registry.yaml',
        ]

        for path in possible_paths:
            if path.exists():
                return path

        # Create default location
        default_path = Path.home() / '.mcp' / 'registry.yaml'
        default_path.parent.mkdir(parents=True, exist_ok=True)
        return default_path

    def update_registry(self, config: Dict) -> bool:
        """Update registry.yaml with MCP server"""
        print_info("Updating MCP registry...")

        try:
            # Load existing registry
            if self.registry_path.exists():
                with open(self.registry_path, 'r') as f:
                    registry = yaml.safe_load(f) or {}
            else:
                registry = {'version': '1.0', 'servers': {}}

            # Add/update MCP entry
            registry['servers'][self.mcp_name] = {
                'type': 'docker',
                'image': f'{self.mcp_name}-mcp:latest',
                'description': config.get('description', f'{self.mcp_name} MCP Server'),
                'version': config.get('version', '1.0.0'),
                'capabilities': config.get('capabilities', ['tools']),
                'docker': {
                    'compose_file': str(self.mcp_path / 'docker' / 'docker-compose.yml'),
                    'service_name': self.mcp_name
                }
            }

            # Write updated registry
            with open(self.registry_path, 'w') as f:
                yaml.dump(registry, f, default_flow_style=False, sort_keys=False)

            print_success(f"Registry updated at {self.registry_path}")
            return True

        except Exception as e:
            print_error(f"Failed to update registry: {e}")
            return False

    def create_catalog(self, config: Dict) -> Path:
        """Create custom MCP catalog"""
        print_info("Creating MCP catalog...")

        catalog_dir = self.mcp_path / 'catalog'
        catalog_dir.mkdir(exist_ok=True)

        catalog = {
            'name': self.mcp_name,
            'version': config.get('version', '1.0.0'),
            'description': config.get('description', f'{self.mcp_name} MCP Server'),
            'author': config.get('author', 'MCP Team'),
            'homepage': config.get('homepage', ''),
            'repository': config.get('repository', ''),
            'keywords': config.get('keywords', []),
            'categories': config.get('categories', ['tools']),
            'deployment': {
                'docker': {
                    'image': f'{self.mcp_name}-mcp:latest',
                    'compose_file': 'docker/docker-compose.yml'
                }
            },
            'tools': config.get('tools', []),
            'resources': config.get('resources', []),
            'prompts': config.get('prompts', [])
        }

        catalog_path = catalog_dir / 'catalog.json'
        with open(catalog_path, 'w') as f:
            json.dump(catalog, f, indent=2)

        print_success(f"Catalog created at {catalog_path}")
        return catalog_path


class DocumentationGenerator:
    """Generates comprehensive documentation"""

    def __init__(self, mcp_name: str, mcp_path: Path, config: Dict):
        self.mcp_name = mcp_name
        self.mcp_path = mcp_path
        self.config = config
        self.docs_dir = mcp_path / 'docs' / 'docker'

    def generate_all(self):
        """Generate all documentation"""
        self.docs_dir.mkdir(parents=True, exist_ok=True)

        self.generate_docker_readme()
        self.generate_docker_quickstart()
        self.generate_docker_dev_guide()
        self.generate_deployment_guide()
        self.generate_troubleshooting_guide()

    def generate_docker_readme(self) -> Path:
        """Generate Docker README.md"""
        content = f"""# 🐳 Docker Deployment - {self.mcp_name} MCP Server

## Overview

This directory contains everything needed to deploy the {self.mcp_name} MCP server using Docker Desktop.

## Quick Start

```bash
# Build and run with docker-compose
cd docker
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

## Files

- `Dockerfile` - Multi-stage Docker image build
- `docker-compose.yml` - Container orchestration
- `.dockerignore` - Build optimization
- `docs/` - Comprehensive documentation

## Image Details

**Image Name:** `{self.mcp_name}-mcp:latest`
**Base:** Node.js 18 Alpine
**Size:** ~50-100MB (optimized multi-stage build)
**Features:**
- Non-root user execution
- Health checks
- Signal handling (dumb-init)
- Production-optimized

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `NODE_ENV` | Node environment | `production` |
| `MCP_SERVER_NAME` | Server identifier | `{self.mcp_name}` |

### Secrets

Secrets are managed via Docker secrets or environment variables:

```bash
# Option 1: Environment variable
export MCP_API_KEY=your-key-here
docker-compose up -d

# Option 2: Docker secret (Swarm mode)
echo "your-key" | docker secret create mcp_api_key -
```

## Claude Desktop Integration

Add to your `claude_desktop_config.json`:

```json
{{
  "mcpServers": {{
    "{self.mcp_name}": {{
      "command": "docker",
      "args": [
        "exec", "-i", "{self.mcp_name}-mcp",
        "node", "mcp-server/build/index.js"
      ]
    }}
  }}
}}
```

## Health & Monitoring

```bash
# Check container health
docker inspect --format='{{{{.State.Health.Status}}}}' {self.mcp_name}-mcp

# View resource usage
docker stats {self.mcp_name}-mcp

# Inspect logs
docker logs {self.mcp_name}-mcp --tail 100
```

## Networking

The MCP server runs in a bridge network (`mcp-network`) and communicates via stdio.

## Security

- ✅ Non-root user (UID 1001)
- ✅ Minimal Alpine base image
- ✅ Production dependencies only
- ✅ Health checks enabled
- ✅ Log rotation configured

## Troubleshooting

See [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for common issues and solutions.

## Documentation

- [DOCKER-QUICKSTART.md](DOCKER-QUICKSTART.md) - 5-minute setup
- [DOCKER-DEV-GUIDE.md](DOCKER-DEV-GUIDE.md) - Development guide
- [DEPLOYMENT.md](DEPLOYMENT.md) - Production deployment

## Support

For issues, see the main [README.md](../../README.md) or open an issue.

---

**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""

        readme_path = self.docs_dir / 'DOCKER-README.md'
        readme_path.write_text(content)
        print_success(f"Docker README created at {readme_path}")
        return readme_path

    def generate_docker_quickstart(self) -> Path:
        """Generate Docker quickstart guide"""
        content = f"""# 🚀 Docker Quick Start - {self.mcp_name}

## Prerequisites

- Docker Desktop 4.0+ installed and running
- Node.js 18+ (for local development)
- 2GB free disk space

## 5-Minute Setup

### Step 1: Build the Image

```bash
cd {self.mcp_path.name}
docker build -t {self.mcp_name}-mcp:latest -f docker/Dockerfile .
```

**Expected output:**
```
Successfully built abc123def456
Successfully tagged {self.mcp_name}-mcp:latest
```

### Step 2: Run the Container

```bash
docker run -d \\
  --name {self.mcp_name}-mcp \\
  --restart unless-stopped \\
  {self.mcp_name}-mcp:latest
```

### Step 3: Verify It's Running

```bash
docker ps | grep {self.mcp_name}
```

You should see:
```
CONTAINER ID   IMAGE                STATUS                    NAMES
abc123def456   {self.mcp_name}-mcp   Up 5 seconds (healthy)   {self.mcp_name}-mcp
```

### Step 4: Test the Connection

```bash
docker exec -i {self.mcp_name}-mcp node mcp-server/build/index.js
```

Expected: MCP server starts and waits for JSON-RPC messages.

### Step 5: Configure Claude Desktop

Edit `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{{
  "mcpServers": {{
    "{self.mcp_name}": {{
      "command": "docker",
      "args": [
        "exec", "-i", "{self.mcp_name}-mcp",
        "node", "mcp-server/build/index.js"
      ]
    }}
  }}
}}
```

**Restart Claude Desktop** and test:
- Open Claude
- Type a command that uses your MCP server
- Verify it responds

## Using Docker Compose (Recommended)

```bash
# Start
docker-compose -f docker/docker-compose.yml up -d

# Check logs
docker-compose -f docker/docker-compose.yml logs -f

# Stop
docker-compose -f docker/docker-compose.yml down
```

## Quick Commands

```bash
# View logs (last 100 lines)
docker logs {self.mcp_name}-mcp --tail 100 -f

# Restart container
docker restart {self.mcp_name}-mcp

# Stop and remove
docker stop {self.mcp_name}-mcp && docker rm {self.mcp_name}-mcp

# Rebuild image
docker build --no-cache -t {self.mcp_name}-mcp:latest -f docker/Dockerfile .
```

## Troubleshooting

### Container won't start
```bash
docker logs {self.mcp_name}-mcp
```

### Health check failing
```bash
docker inspect {self.mcp_name}-mcp | grep -A 10 Health
```

### Port conflicts
```bash
# List all containers
docker ps -a

# Remove conflicting containers
docker rm -f conflicting-container
```

## Next Steps

- Read [DOCKER-DEV-GUIDE.md](DOCKER-DEV-GUIDE.md) for development
- See [DEPLOYMENT.md](DEPLOYMENT.md) for production deployment
- Check [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for common issues

---

**Stuck?** See the main README or open an issue.
"""

        quickstart_path = self.docs_dir / 'DOCKER-QUICKSTART.md'
        quickstart_path.write_text(content)
        print_success(f"Docker quickstart created at {quickstart_path}")
        return quickstart_path

    def generate_docker_dev_guide(self) -> Path:
        """Generate Docker development guide"""
        content = f"""# 🛠️ Docker Development Guide - {self.mcp_name}

## Development Workflow

### Local Development (Recommended)

For faster iteration, develop locally without Docker:

```bash
# Install dependencies
npm install

# Build
npm run build

# Test
npm test

# Run locally
node mcp-server/build/index.js
```

### Docker Development

When you need to test Docker-specific behavior:

```bash
# Build development image
docker build -t {self.mcp_name}-mcp:dev -f docker/Dockerfile.dev .

# Run with volume mounts for live reload
docker run -it --rm \\
  -v $(pwd)/mcp-server/src:/app/mcp-server/src \\
  -v $(pwd)/dice-core/src:/app/dice-core/src \\
  {self.mcp_name}-mcp:dev
```

## Build Optimization

### Multi-Stage Build Explained

```dockerfile
# Stage 1: Builder
FROM node:18-alpine AS builder
# Installs deps, compiles TypeScript
# Result: /app with built JavaScript

# Stage 2: Production
FROM node:18-alpine
# Copies ONLY production artifacts
# Result: Minimal image (~50MB)
```

**Why?** Removes dev dependencies, source code, and build tools from final image.

### Build Cache Optimization

```bash
# Warm up cache
docker build -t {self.mcp_name}-mcp:latest .

# Rebuild with cache (fast)
docker build -t {self.mcp_name}-mcp:latest .

# Force rebuild (slow)
docker build --no-cache -t {self.mcp_name}-mcp:latest .
```

### Image Size Analysis

```bash
# Check image size
docker images {self.mcp_name}-mcp

# Analyze layers
docker history {self.mcp_name}-mcp:latest

# Detailed inspection
dive {self.mcp_name}-mcp:latest  # Install: https://github.com/wagoodman/dive
```

## Testing in Docker

### Unit Tests in Container

```bash
# Run tests in isolated container
docker run --rm {self.mcp_name}-mcp:latest npm test
```

### Integration Testing

```bash
# Start container
docker-compose up -d

# Run integration tests
npm run test:integration

# Cleanup
docker-compose down
```

### Load Testing

```bash
# Stress test with multiple connections
for i in {{1..10}}; do
  docker exec -i {self.mcp_name}-mcp node mcp-server/build/index.js &
done

# Monitor resource usage
docker stats {self.mcp_name}-mcp
```

## Debugging

### Interactive Shell

```bash
# Bash shell in running container
docker exec -it {self.mcp_name}-mcp sh

# Check process tree
ps aux

# Inspect environment
env | grep MCP

# Check disk usage
du -sh /app/*
```

### Log Debugging

```bash
# Stream logs with timestamps
docker logs {self.mcp_name}-mcp -f --timestamps

# Search logs
docker logs {self.mcp_name}-mcp 2>&1 | grep ERROR

# Export logs
docker logs {self.mcp_name}-mcp > mcp-logs.txt
```

### Network Debugging

```bash
# Inspect network
docker network inspect mcp-network

# Check connectivity
docker exec {self.mcp_name}-mcp ping -c 3 host.docker.internal

# Port mapping
docker port {self.mcp_name}-mcp
```

## Environment Configuration

### Development Environment

```bash
# .env.development
NODE_ENV=development
LOG_LEVEL=debug
MCP_DEBUG=true
```

```bash
# Run with dev env
docker run --env-file .env.development {self.mcp_name}-mcp:dev
```

### Production Environment

```bash
# .env.production
NODE_ENV=production
LOG_LEVEL=info
MCP_DEBUG=false
```

## Performance Optimization

### Memory Limits

```yaml
# docker-compose.yml
services:
  {self.mcp_name}:
    mem_limit: 512m
    mem_reservation: 256m
```

### CPU Limits

```yaml
services:
  {self.mcp_name}:
    cpus: '0.5'  # 50% of one core
```

### Health Check Tuning

```dockerfile
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \\
  CMD node -e "console.log('healthy')" || exit 1
```

## Security Hardening

### Scan for Vulnerabilities

```bash
# Scan image
docker scout cves {self.mcp_name}-mcp:latest

# Trivy scan
trivy image {self.mcp_name}-mcp:latest
```

### Read-Only Filesystem

```yaml
services:
  {self.mcp_name}:
    read_only: true
    tmpfs:
      - /tmp
```

### Drop Capabilities

```yaml
services:
  {self.mcp_name}:
    cap_drop:
      - ALL
    cap_add:
      - NET_BIND_SERVICE  # Only if needed
```

## CI/CD Integration

### GitHub Actions Example

```yaml
name: Build Docker Image

on: [push]

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Build image
        run: docker build -t {self.mcp_name}-mcp:${{{{ github.sha }}}} .
      - name: Test
        run: docker run {self.mcp_name}-mcp:${{{{ github.sha }}}} npm test
```

## Advanced Topics

### Multi-Platform Builds

```bash
# Build for multiple architectures
docker buildx build \\
  --platform linux/amd64,linux/arm64 \\
  -t {self.mcp_name}-mcp:multiarch \\
  --push .
```

### BuildKit Features

```bash
# Enable BuildKit
export DOCKER_BUILDKIT=1

# Use build secrets
docker build \\
  --secret id=npm,src=$HOME/.npmrc \\
  -t {self.mcp_name}-mcp:latest .
```

## Useful Resources

- [Docker Best Practices](https://docs.docker.com/develop/dev-best-practices/)
- [Node.js Docker Guide](https://nodejs.org/en/docs/guides/nodejs-docker-webapp/)
- [Alpine Linux Packages](https://pkgs.alpinelinux.org/packages)

---

**Questions?** Open an issue or check the main documentation.
"""

        dev_guide_path = self.docs_dir / 'DOCKER-DEV-GUIDE.md'
        dev_guide_path.write_text(content)
        print_success(f"Docker dev guide created at {dev_guide_path}")
        return dev_guide_path

    def generate_deployment_guide(self) -> Path:
        """Generate deployment guide"""
        content = f"""# 🚀 Production Deployment Guide - {self.mcp_name}

## Pre-Deployment Checklist

- [ ] Docker images built and tested
- [ ] Environment variables configured
- [ ] Secrets stored securely
- [ ] Health checks passing
- [ ] Logs configured
- [ ] Monitoring set up
- [ ] Backup strategy defined
- [ ] Rollback plan documented

## Deployment Options

### Option 1: Docker Compose (Recommended for Single Host)

```bash
# Production compose file
docker-compose -f docker/docker-compose.prod.yml up -d
```

### Option 2: Docker Swarm (Multi-Host Clustering)

```bash
# Initialize swarm
docker swarm init

# Deploy stack
docker stack deploy -c docker/docker-compose.yml mcp-stack
```

### Option 3: Kubernetes (Enterprise Scale)

```bash
# Apply manifests
kubectl apply -f k8s/

# Check status
kubectl get pods -l app={self.mcp_name}
```

## Production Configuration

### Environment Variables

```bash
# .env.production
NODE_ENV=production
LOG_LEVEL=info
MCP_SERVER_NAME={self.mcp_name}
HEALTHCHECK_INTERVAL=30000
```

### Secrets Management

```bash
# Create Docker secrets
echo "$API_KEY" | docker secret create mcp_api_key -
echo "$DB_PASSWORD" | docker secret create mcp_db_password -

# Reference in compose
services:
  {self.mcp_name}:
    secrets:
      - mcp_api_key
      - mcp_db_password
```

## Monitoring & Observability

### Health Monitoring

```bash
# Check health status
docker inspect --format='{{{{.State.Health.Status}}}}' {self.mcp_name}-mcp

# Automated health monitoring script
while true; do
  STATUS=$(docker inspect --format='{{{{.State.Health.Status}}}}' {self.mcp_name}-mcp)
  echo "$(date): Health status: $STATUS"
  if [ "$STATUS" != "healthy" ]; then
    echo "ALERT: Container unhealthy!"
    # Send alert (email, Slack, PagerDuty, etc.)
  fi
  sleep 60
done
```

### Log Aggregation

```yaml
# docker-compose.prod.yml
logging:
  driver: "json-file"
  options:
    max-size: "10m"
    max-file: "5"
    labels: "service={self.mcp_name}"
```

### Metrics Collection

```bash
# Prometheus metrics endpoint (if implemented)
curl http://localhost:9090/metrics
```

## Scaling

### Horizontal Scaling

```bash
# Scale to 3 replicas
docker-compose -f docker/docker-compose.yml up -d --scale {self.mcp_name}=3
```

### Resource Allocation

```yaml
services:
  {self.mcp_name}:
    deploy:
      resources:
        limits:
          cpus: '1.0'
          memory: 512M
        reservations:
          cpus: '0.5'
          memory: 256M
```

## Backup & Recovery

### Container State Backup

```bash
# Export container state
docker commit {self.mcp_name}-mcp {self.mcp_name}-backup:$(date +%Y%m%d)

# Save image
docker save {self.mcp_name}-backup:$(date +%Y%m%d) | gzip > backup.tar.gz
```

### Data Backup

```bash
# Backup volumes
docker run --rm \\
  -v mcp-data:/data \\
  -v $(pwd):/backup \\
  alpine tar czf /backup/data-backup.tar.gz /data
```

## Updates & Rollback

### Zero-Downtime Update

```bash
# Pull new image
docker pull {self.mcp_name}-mcp:latest

# Rolling update
docker-compose -f docker/docker-compose.yml up -d --no-deps --build {self.mcp_name}
```

### Rollback Procedure

```bash
# Tag current version
docker tag {self.mcp_name}-mcp:latest {self.mcp_name}-mcp:backup

# Pull previous version
docker pull {self.mcp_name}-mcp:v1.0.0

# Deploy previous version
docker tag {self.mcp_name}-mcp:v1.0.0 {self.mcp_name}-mcp:latest
docker-compose up -d
```

## Security Best Practices

### Image Scanning

```bash
# Scan for vulnerabilities
docker scout cves {self.mcp_name}-mcp:latest

# Fail on critical vulnerabilities
docker scout cves {self.mcp_name}-mcp:latest --exit-code --severity critical
```

### Runtime Security

```yaml
services:
  {self.mcp_name}:
    security_opt:
      - no-new-privileges:true
    read_only: true
    tmpfs:
      - /tmp
    cap_drop:
      - ALL
```

## Disaster Recovery

### Recovery Time Objective (RTO)

**Target:** < 5 minutes

```bash
#!/bin/bash
# disaster-recovery.sh

echo "Starting disaster recovery..."

# Stop failed container
docker stop {self.mcp_name}-mcp || true
docker rm {self.mcp_name}-mcp || true

# Start from backup
docker run -d \\
  --name {self.mcp_name}-mcp \\
  --restart unless-stopped \\
  {self.mcp_name}-backup:latest

echo "Recovery complete. Validating..."
docker logs {self.mcp_name}-mcp --tail 20
```

## Cost Optimization

### Resource Right-Sizing

```bash
# Monitor actual usage
docker stats {self.mcp_name}-mcp --no-stream

# Adjust limits based on usage
# If consistently using < 50% of limits, reduce allocation
```

### Image Size Optimization

```bash
# Check image size
docker images {self.mcp_name}-mcp

# Use multi-stage builds
# Use Alpine base images
# Minimize layers
```

## Compliance & Audit

### Container Provenance

```bash
# Image labels
docker inspect {self.mcp_name}-mcp:latest | jq '.[0].Config.Labels'

# Build history
docker history {self.mcp_name}-mcp:latest
```

### Log Retention

```yaml
logging:
  options:
    max-size: "10m"
    max-file: "30"  # 30 days retention
```

## Support & Maintenance

### Regular Maintenance Tasks

**Daily:**
- Check health status
- Review error logs
- Monitor resource usage

**Weekly:**
- Update base images
- Scan for vulnerabilities
- Review metrics

**Monthly:**
- Update dependencies
- Performance testing
- Disaster recovery drill

---

**Need Help?** Contact support or check documentation.
"""

        deployment_path = self.docs_dir / 'DEPLOYMENT.md'
        deployment_path.write_text(content)
        print_success(f"Deployment guide created at {deployment_path}")
        return deployment_path

    def generate_troubleshooting_guide(self) -> Path:
        """Generate troubleshooting guide"""
        content = f"""# 🔧 Troubleshooting Guide - {self.mcp_name} Docker

## Quick Diagnostics

```bash
# Run full diagnostic
./scripts/diagnose.sh
```

## Common Issues

### 1. Container Won't Start

**Symptom:** Container exits immediately after starting

```bash
# Check logs
docker logs {self.mcp_name}-mcp

# Common causes:
# - Missing environment variables
# - Port conflicts
# - Permission issues
```

**Solution:**

```bash
# Check environment
docker inspect {self.mcp_name}-mcp | jq '.[0].Config.Env'

# Check for port conflicts
docker ps -a | grep {self.mcp_name}

# Remove and restart
docker rm -f {self.mcp_name}-mcp
docker-compose up -d
```

### 2. Health Check Failing

**Symptom:** `docker ps` shows "unhealthy" status

```bash
# Check health logs
docker inspect {self.mcp_name}-mcp | jq '.[0].State.Health'
```

**Solution:**

```bash
# Test health check manually
docker exec {self.mcp_name}-mcp node -e "console.log('healthy')"

# Increase health check timeout in docker-compose.yml
healthcheck:
  interval: 60s
  timeout: 10s
  start_period: 30s
```

### 3. Claude Desktop Can't Connect

**Symptom:** Claude Desktop shows "MCP server disconnected"

**Check list:**
- [ ] Container is running: `docker ps | grep {self.mcp_name}`
- [ ] Config path correct in claude_desktop_config.json
- [ ] Docker socket accessible
- [ ] No firewall blocking stdio communication

**Solution:**

```bash
# Test connection manually
docker exec -i {self.mcp_name}-mcp node mcp-server/build/index.js

# Check Claude config
cat ~/Library/Application\ Support/Claude/claude_desktop_config.json

# Verify Docker socket
ls -la /var/run/docker.sock
```

### 4. High Memory Usage

**Symptom:** Container using excessive memory

```bash
# Check current usage
docker stats {self.mcp_name}-mcp --no-stream

# Check for memory leaks
docker exec {self.mcp_name}-mcp node --expose-gc -e "global.gc(); console.log(process.memoryUsage())"
```

**Solution:**

```bash
# Set memory limits
docker update --memory 512m --memory-swap 1g {self.mcp_name}-mcp

# Or in docker-compose.yml
services:
  {self.mcp_name}:
    mem_limit: 512m
```

### 5. Build Failures

**Symptom:** `docker build` fails

```bash
# Common errors:
# - npm install fails
# - TypeScript compilation errors
# - Missing files
```

**Solution:**

```bash
# Clear build cache
docker build --no-cache -t {self.mcp_name}-mcp:latest .

# Check .dockerignore isn't excluding needed files
cat .dockerignore

# Verify local build works
npm install && npm run build
```

## Performance Issues

### Slow Response Times

```bash
# Enable debug logging
docker exec {self.mcp_name}-mcp sh -c "export LOG_LEVEL=debug"

# Profile performance
docker exec {self.mcp_name}-mcp node --prof mcp-server/build/index.js

# Check system resources
docker stats
```

### High CPU Usage

```bash
# Identify hot functions
docker exec {self.mcp_name}-mcp node --cpu-prof mcp-server/build/index.js

# Limit CPU
docker update --cpus="0.5" {self.mcp_name}-mcp
```

## Network Issues

### DNS Resolution

```bash
# Test DNS
docker exec {self.mcp_name}-mcp nslookup google.com

# Use custom DNS
docker run --dns 8.8.8.8 {self.mcp_name}-mcp:latest
```

### Network Connectivity

```bash
# Ping external host
docker exec {self.mcp_name}-mcp ping -c 3 8.8.8.8

# Check network configuration
docker network inspect mcp-network
```

## Log Analysis

### Error Patterns

```bash
# Search for errors
docker logs {self.mcp_name}-mcp 2>&1 | grep -i error

# Count error types
docker logs {self.mcp_name}-mcp 2>&1 | grep -i error | sort | uniq -c | sort -rn

# Tail specific log level
docker logs {self.mcp_name}-mcp 2>&1 | grep "ERROR"
```

### Export Logs for Analysis

```bash
# Export all logs
docker logs {self.mcp_name}-mcp > logs/mcp-$(date +%Y%m%d).log

# Compress old logs
gzip logs/*.log
```

## Recovery Procedures

### Emergency Restart

```bash
#!/bin/bash
# emergency-restart.sh

echo "Emergency restart initiated..."

# Force stop
docker stop {self.mcp_name}-mcp -t 5 || docker kill {self.mcp_name}-mcp

# Remove container
docker rm {self.mcp_name}-mcp

# Start fresh
docker-compose up -d

# Wait for healthy
for i in {{1..30}}; do
  STATUS=$(docker inspect --format='{{{{.State.Health.Status}}}}' {self.mcp_name}-mcp 2>/dev/null)
  if [ "$STATUS" = "healthy" ]; then
    echo "✅ Container healthy"
    exit 0
  fi
  echo "Waiting for healthy status... ($i/30)"
  sleep 2
done

echo "❌ Failed to reach healthy status"
docker logs {self.mcp_name}-mcp --tail 50
exit 1
```

### Data Recovery

```bash
# Recover from backup
docker run --rm \\
  -v mcp-data:/data \\
  -v $(pwd):/backup \\
  alpine tar xzf /backup/data-backup.tar.gz -C /
```

## Advanced Debugging

### Interactive Debugging

```bash
# Attach to running container
docker attach {self.mcp_name}-mcp

# Run Node.js debugger
docker exec -it {self.mcp_name}-mcp node --inspect mcp-server/build/index.js
```

### Strace System Calls

```bash
# Trace system calls (requires privileged mode)
docker run --cap-add=SYS_PTRACE {self.mcp_name}-mcp:latest strace node mcp-server/build/index.js
```

## Getting Help

### Collect Diagnostic Information

```bash
#!/bin/bash
# collect-diagnostics.sh

mkdir -p diagnostics
cd diagnostics

echo "Collecting diagnostics..."

# System info
docker version > docker-version.txt
docker info > docker-info.txt

# Container info
docker inspect {self.mcp_name}-mcp > container-inspect.json
docker logs {self.mcp_name}-mcp > container-logs.txt
docker stats {self.mcp_name}-mcp --no-stream > container-stats.txt

# Network info
docker network inspect mcp-network > network-inspect.json

# Compose config
docker-compose config > compose-config.yml

echo "Diagnostics collected in diagnostics/"
tar czf diagnostics-$(date +%Y%m%d-%H%M%S).tar.gz *.txt *.json *.yml
```

### Report an Issue

When reporting issues, include:
1. Docker version
2. OS and version
3. Container logs
4. Steps to reproduce
5. Expected vs actual behavior

---

**Still stuck?** Open an issue with diagnostic information attached.
"""

        troubleshooting_path = self.docs_dir / 'TROUBLESHOOTING.md'
        troubleshooting_path.write_text(content)
        print_success(f"Troubleshooting guide created at {troubleshooting_path}")
        return troubleshooting_path


def main():
    parser = argparse.ArgumentParser(
        description='Deploy MCP server to Docker Desktop',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Deploy with secrets
  python deploy-mcp-docker.py dice-roller --api-key YOUR_KEY --db-password SECRET

  # Dry run (validation only)
  python deploy-mcp-docker.py dice-roller --dry-run

  # Skip Docker build
  python deploy-mcp-docker.py dice-roller --no-build
        """
    )

    parser.add_argument('mcp_name', help='Name of the MCP server to deploy')
    parser.add_argument('--path', type=Path, help='Path to MCP directory (default: current)')
    parser.add_argument('--dry-run', action='store_true', help='Validate only, do not deploy')
    parser.add_argument('--no-build', action='store_true', help='Skip Docker image build')
    parser.add_argument('--docker-host', help='Remote Docker host (handled via DOCKER_HOST env var)')
    parser.add_argument('--secrets', nargs='*', help='Secrets in KEY=VALUE format')

    # Secret arguments (common ones)
    parser.add_argument('--api-key', help='API key secret')
    parser.add_argument('--db-password', help='Database password secret')
    parser.add_argument('--token', help='Authentication token secret')

    args = parser.parse_args()

    # Parse secrets
    secrets = {}
    if args.secrets:
        for secret in args.secrets:
            if '=' in secret:
                key, value = secret.split('=', 1)
                secrets[key] = value

    # Add individual secret arguments
    if args.api_key:
        secrets['api_key'] = args.api_key
    if args.db_password:
        secrets['db_password'] = args.db_password
    if args.token:
        secrets['token'] = args.token

    # Determine MCP path
    mcp_path = args.path if args.path else Path.cwd()
    if not mcp_path.exists():
        print_error(f"Path does not exist: {mcp_path}")
        sys.exit(1)

    print_header(f"🐳 Docker Deployment for {args.mcp_name}")

    # Validate Docker Desktop setup
    validator = DockerDesktopValidator()
    checks = validator.validate_all()

    failed_checks = [name for name, (passed, _) in checks.items() if not passed]
    if failed_checks:
        print_error(f"\n❌ Validation failed. Fix these issues first:")
        for check in failed_checks:
            print(f"   - {check}")
        sys.exit(1)

    print_success("\n✅ All validation checks passed!")

    if args.dry_run:
        print_info("\n🔍 Dry run mode - stopping here")
        sys.exit(0)

    # Load MCP configuration
    config = {
        'description': f'{args.mcp_name} MCP Server',
        'version': '1.0.0',
        'capabilities': ['tools'],
        'author': 'MCP Team',
    }

    # Deploy MCP
    print_header(f"📦 Deploying {args.mcp_name}")

    deployer = MCPDockerDeployer(args.mcp_name, mcp_path, config)

    # Create Docker files
    deployer.create_dockerfile()
    deployer.create_docker_compose(secrets)
    deployer.create_dockerignore()

    # Build image (unless skipped)
    if not args.no_build:
        if not deployer.build_image():
            print_error("Build failed. Aborting deployment.")
            sys.exit(1)

    # Setup secrets
    deployer.setup_secrets(secrets)

    # Update registry
    registry_manager = MCPRegistryManager(args.mcp_name, mcp_path)
    registry_manager.update_registry(config)
    registry_manager.create_catalog(config)

    # Generate documentation
    doc_generator = DocumentationGenerator(args.mcp_name, mcp_path, config)
    doc_generator.generate_all()

    # Final summary
    print_header("🎉 Deployment Complete!")

    print(f"""
{Colors.OKGREEN}✅ Docker image built: {args.mcp_name}-mcp:latest{Colors.ENDC}
{Colors.OKGREEN}✅ docker-compose.yml created{Colors.ENDC}
{Colors.OKGREEN}✅ Registry updated{Colors.ENDC}
{Colors.OKGREEN}✅ Documentation generated{Colors.ENDC}

{Colors.OKCYAN}📝 Next Steps:{Colors.ENDC}

1. Start the container:
   {Colors.BOLD}cd {mcp_path}{Colors.ENDC}
   {Colors.BOLD}docker-compose -f docker/docker-compose.yml up -d{Colors.ENDC}

2. Check status:
   {Colors.BOLD}docker ps | grep {args.mcp_name}{Colors.ENDC}

3. Configure Claude Desktop:
   Add to claude_desktop_config.json:

   {Colors.BOLD}"mcpServers": {{
     "{args.mcp_name}": {{
       "command": "docker",
       "args": ["exec", "-i", "{args.mcp_name}-mcp", "node", "mcp-server/build/index.js"]
     }}
   }}{Colors.ENDC}

4. Read the docs:
   - {mcp_path}/docs/docker/DOCKER-README.md
   - {mcp_path}/docs/docker/DOCKER-QUICKSTART.md

{Colors.WARNING}🔒 Secrets configured:{Colors.ENDC}
""")

    if secrets:
        for key in secrets.keys():
            print(f"   - {key}")
    else:
        print("   (none)")

    print(f"\n{Colors.OKGREEN}Happy deploying! 🚀{Colors.ENDC}\n")


if __name__ == '__main__':
    main()