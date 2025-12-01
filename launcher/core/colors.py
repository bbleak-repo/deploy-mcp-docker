"""
Terminal color output utilities
"""

class Colors:
    """ANSI color codes for terminal output"""
    RESET = "\033[0m"
    BOLD = "\033[1m"

    # Foreground colors
    BLACK = "\033[30m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"

    # Bright foreground colors
    BRIGHT_BLACK = "\033[90m"
    BRIGHT_RED = "\033[91m"
    BRIGHT_GREEN = "\033[92m"
    BRIGHT_YELLOW = "\033[93m"
    BRIGHT_BLUE = "\033[94m"
    BRIGHT_MAGENTA = "\033[95m"
    BRIGHT_CYAN = "\033[96m"
    BRIGHT_WHITE = "\033[97m"


def colored(text: str, color: str) -> str:
    """Return text wrapped with color codes"""
    return f"{color}{text}{Colors.RESET}"


def success(text: str) -> str:
    """Green success message"""
    return colored(f"✅ {text}", Colors.GREEN)


def error(text: str) -> str:
    """Red error message"""
    return colored(f"❌ {text}", Colors.RED)


def info(text: str) -> str:
    """Blue info message"""
    return colored(f"ℹ️  {text}", Colors.BLUE)


def warning(text: str) -> str:
    """Yellow warning message"""
    return colored(f"⚠️  {text}", Colors.YELLOW)


def header(text: str) -> str:
    """Cyan header message"""
    return colored(f"\n{'='*60}\n{text}\n{'='*60}", Colors.CYAN)


def subheader(text: str) -> str:
    """Bold subheader message"""
    return colored(f"\n{text}", Colors.BOLD)