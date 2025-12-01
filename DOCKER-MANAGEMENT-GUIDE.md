# Docker Management Guide - Swiss Army Knife Edition

## Overview

The deployment tool has evolved into a comprehensive Docker management system with:

- **Deployment** (launcher.py) - Deploy MCPs to Docker (local & remote)
- **Management** (launcher_enhanced.py) - Monitor, troubleshoot, and manage containers
- **Remote Setup** - Configure Docker for remote access
- **Transport Config** - MCP transport options (stdio, SSE, HTTP)

## Quick Reference

### Deployment Commands (launcher.py)

```bash
# Local deployment
python launcher.py deploy dice-roller --path ./dice

# Remote deployment via SSH
python launcher.py deploy dice-roller --path ./dice --docker-host ssh://user@macbook.local

# Remote deployment via TCP
python launcher.py deploy dice-roller --path ./dice --docker-host tcp://192.168.1.100:2376

# Verify setup without deploying
python launcher.py verify dice-roller --path ./dice
```

### Management Commands (launcher_enhanced.py)

```bash
# Docker status and diagnostics
python launcher_enhanced.py status
python launcher_enhanced.py diagnostics

# List containers
python launcher_enhanced.py list              # Running MCP containers
python launcher_enhanced.py list --all        # All MCP containers

# Container operations
python launcher_enhanced.py start dice-roller-mcp
python launcher_enhanced.py stop dice-roller-mcp
python launcher_enhanced.py restart dice-roller-mcp
python launcher_enhanced.py logs dice-roller-mcp --lines 50
python launcher_enhanced.py stats dice-roller-mcp

# Remote Docker setup
python launcher_enhanced.py setup-remote user@macbook.local

# MCP transport info
python launcher_enhanced.py transport-info

# Cleanup
python launcher_enhanced.py cleanup
python launcher_enhanced.py cleanup --volumes  # WARNING: Removes volumes!
```

## Detailed Features

### 1. Docker Desktop Status

Check if Docker Desktop is running and view configuration:

```bash
python launcher_enhanced.py status
```

**Shows:**
- Docker daemon status
- Client and server versions
- Current Docker context
- Available contexts

### 2. Container Management

#### List Containers

```bash
# Running MCP containers only
python launcher_enhanced.py list

# All MCP containers (including stopped)
python launcher_enhanced.py list --all
```

#### Start/Stop/Restart

```bash
# Start a stopped container
python launcher_enhanced.py start dice-roller-mcp

# Stop a running container
python launcher_enhanced.py stop dice-roller-mcp

# Restart (useful after config changes)
python launcher_enhanced.py restart dice-roller-mcp
```

#### View Logs

```bash
# Last 100 lines (default)
python launcher_enhanced.py logs dice-roller-mcp

# Last 50 lines
python launcher_enhanced.py logs dice-roller-mcp --lines 50

# Search logs for errors
python launcher_enhanced.py logs dice-roller-mcp | grep ERROR
```

#### Resource Usage

```bash
# View CPU, memory, network I/O
python launcher_enhanced.py stats dice-roller-mcp
```

**Example output:**
```
CPU:     2.5%
Memory:  45.2MiB / 1.952GiB
Mem %:   2.26%
Net I/O: 1.2kB / 850B
Block I/O: 0B / 0B
```

### 3. Remote Docker Setup

#### SSH-Based Remote Access (Recommended)

The safest way to access remote Docker:

```bash
python launcher_enhanced.py setup-remote user@macbook.local
```

**This provides a complete guide including:**
1. Testing SSH access
2. Adding user to docker group
3. Creating Docker context
4. Using the remote context
5. Deployment examples

**Benefits:**
- ✅ Secure (SSH encryption)
- ✅ No Docker daemon configuration changes
- ✅ Works through firewalls
- ✅ Standard SSH port (22)

#### Example Workflow

```bash
# 1. Setup remote access (follow the guide)
python launcher_enhanced.py setup-remote admin@192.168.1.100

# 2. Test SSH access
ssh admin@192.168.1.100 "docker ps"

# 3. Create Docker context
docker context create remote-server --docker "host=ssh://admin@192.168.1.100"

# 4. Deploy to remote Docker
python launcher.py deploy dice-roller --path ./dice --docker-host ssh://admin@192.168.1.100
```

### 4. MCP Transport Configurations

MCPs support different transport protocols. View available options:

```bash
python launcher_enhanced.py transport-info
```

#### Available Transports

**STDIO (Standard I/O)**
- Default, most compatible
- No port mapping required
- Works with Docker exec
- Best for Claude Desktop integration

```json
{
  "mcpServers": {
    "dice-roller": {
      "command": "docker",
      "args": ["exec", "-i", "dice-roller-mcp", "node", "mcp-server/build/index.js"]
    }
  }
}
```

**SSE (Server-Sent Events)**
- HTTP streaming
- Requires port mapping (default 3000)
- Good for web clients

```yaml
# docker-compose.yml
ports:
  - "3000:3000"
environment:
  MCP_TRANSPORT: sse
  MCP_PORT: 3000
```

**HTTP (REST API)**
- Standard HTTP requests
- Requires port mapping (default 3000)
- Good for HTTP clients

```yaml
# docker-compose.yml
ports:
  - "3000:3000"
environment:
  MCP_TRANSPORT: http
  MCP_PORT: 3000
```

### 5. Diagnostics

Run comprehensive Docker diagnostics:

```bash
python launcher_enhanced.py diagnostics
```

**Checks:**
- Container counts (total, running, stopped)
- Image counts
- Disk usage (images, containers, volumes, build cache)
- System info (OS, CPUs, memory)

**Example output:**
```
Containers:
  Total:   5
  Running: 3
  Stopped: 2
  Images:  8

Disk Usage:
  Images: 2.1GB (reclaimable: 1.5GB)
  Containers: 45MB (reclaimable: 12MB)
  Volumes: 150MB (reclaimable: 0B)

System Info:
  OS/Arch: Docker Desktop / x86_64
  CPUs:    8
  Memory:  8GB
```

### 6. Cleanup

Remove unused Docker resources to free disk space:

```bash
# Safe cleanup (containers, images, networks)
python launcher_enhanced.py cleanup

# Aggressive cleanup (includes volumes - DANGER!)
python launcher_enhanced.py cleanup --volumes
```

**Warning:** The `--volumes` flag will remove volumes, which may delete persistent data!

## Use Cases

### Use Case 1: Deploy to Remote MacBook

You have a MacBook on your local network running Docker Desktop:

```bash
# 1. Check Docker status locally
python launcher_enhanced.py status

# 2. Setup remote access to MacBook
python launcher_enhanced.py setup-remote user@macbook.local

# 3. Follow the SSH setup guide

# 4. Deploy to remote MacBook
python launcher.py deploy dice-roller --path ./dice --docker-host ssh://user@macbook.local

# 5. Check remote container
python launcher_enhanced.py list
```

### Use Case 2: Monitor Production Container

You have a dice-roller MCP running in production:

```bash
# Check resource usage
python launcher_enhanced.py stats dice-roller-mcp

# View recent logs
python launcher_enhanced.py logs dice-roller-mcp --lines 50

# Check for errors
python launcher_enhanced.py logs dice-roller-mcp | grep ERROR

# Restart if needed
python launcher_enhanced.py restart dice-roller-mcp
```

### Use Case 3: Troubleshoot Container Issues

Your container isn't working:

```bash
# 1. Run diagnostics
python launcher_enhanced.py diagnostics

# 2. Check Docker status
python launcher_enhanced.py status

# 3. List all containers
python launcher_enhanced.py list --all

# 4. View logs
python launcher_enhanced.py logs dice-roller-mcp --lines 100

# 5. Check resource usage
python launcher_enhanced.py stats dice-roller-mcp

# 6. Restart container
python launcher_enhanced.py restart dice-roller-mcp
```

### Use Case 4: Clean Up Disk Space

Docker is using too much disk space:

```bash
# 1. Check disk usage
python launcher_enhanced.py diagnostics

# 2. Clean up unused resources
python launcher_enhanced.py cleanup

# 3. Verify cleanup
python launcher_enhanced.py diagnostics
```

## Architecture

### File Structure

```
G:/Coding/deploy-mcp-docker/
├── launcher.py                    # Deployment tool
├── launcher_enhanced.py           # Management tool (NEW)
├── deploy-mcp-docker.py           # Core deployment script
├── launcher/
│   ├── core/
│   │   ├── remote_docker.py       # Remote Docker connections
│   │   ├── docker_manager.py      # Docker management (NEW)
│   │   ├── venv_manager.py        # Virtual environment
│   │   └── colors.py              # Terminal colors
│   └── docker/
│       └── docker_deploy_launcher.py
└── README.md
```

### Tool Responsibilities

**launcher.py** - Deployment
- Deploy MCPs to Docker
- Build images
- Create compose files
- Generate documentation
- Support local & remote Docker

**launcher_enhanced.py** - Management
- Monitor containers
- View logs and stats
- Start/stop/restart containers
- Docker diagnostics
- Remote access setup
- Transport configuration
- Cleanup utilities

## Remote Docker Configuration

### SSH-Based (Recommended)

**Advantages:**
- Secure (SSH encryption)
- No Docker daemon changes
- Works through firewalls
- Easy to set up

**Requirements:**
- SSH access with key-based auth
- User in docker group on remote host

**Setup:**
```bash
# 1. Add user to docker group on remote
ssh remote-host "sudo usermod -aG docker $USER"

# 2. Logout and login again
ssh remote-host "exit"

# 3. Test access
ssh remote-host "docker ps"

# 4. Create context
docker context create remote-host --docker "host=ssh://user@remote-host"

# 5. Use in deployment
python launcher.py deploy dice --path ./dice --docker-host ssh://user@remote-host
```

### TCP-Based (Advanced)

**Advantages:**
- Direct TCP connection
- Faster than SSH (no encryption overhead)

**Disadvantages:**
- Requires Docker daemon configuration
- Security concerns (use TLS!)
- Firewall rules needed

**Not recommended for production without TLS.**

## Best Practices

### 1. Remote Access
- **Always use SSH** for remote Docker access
- Set up SSH key authentication (no passwords)
- Test SSH access before deployment
- Use Docker contexts for easy switching

### 2. Container Management
- Check logs regularly
- Monitor resource usage
- Restart containers after config changes
- Use proper transport for your use case

### 3. Maintenance
- Run diagnostics periodically
- Clean up unused resources monthly
- Keep Docker Desktop updated
- Monitor disk usage

### 4. Troubleshooting Order
1. Check Docker status
2. Run diagnostics
3. List containers
4. View logs
5. Check resource usage
6. Restart if needed

## Troubleshooting

### Container Won't Start

```bash
# 1. Check logs
python launcher_enhanced.py logs container-name

# 2. Check Docker status
python launcher_enhanced.py status

# 3. Run diagnostics
python launcher_enhanced.py diagnostics

# 4. Try restart
python launcher_enhanced.py restart container-name
```

### High Resource Usage

```bash
# 1. Check stats
python launcher_enhanced.py stats container-name

# 2. View recent logs
python launcher_enhanced.py logs container-name --lines 50

# 3. Restart container
python launcher_enhanced.py restart container-name
```

### Disk Space Issues

```bash
# 1. Check disk usage
python launcher_enhanced.py diagnostics

# 2. Clean up
python launcher_enhanced.py cleanup

# 3. Verify
python launcher_enhanced.py diagnostics
```

### Remote Connection Fails

```bash
# 1. Test SSH
ssh user@remote-host "docker ps"

# 2. Check Docker contexts
python launcher_enhanced.py status

# 3. Setup remote access guide
python launcher_enhanced.py setup-remote user@remote-host
```

## Summary

The launcher system now provides:

✅ **Deployment** - Local & remote Docker deployment
✅ **Monitoring** - Container status, logs, resource usage
✅ **Management** - Start, stop, restart containers
✅ **Diagnostics** - System health checks
✅ **Remote Setup** - SSH-based secure remote access
✅ **Transport Config** - stdio, SSE, HTTP support
✅ **Cleanup** - Disk space management

This Swiss Army knife approach makes Docker management easy and comprehensive!