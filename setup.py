"""
Quick setup script for the HH Vacancies Monitor
"""
import os
import subprocess
import sys
from pathlib import Path

CYAN = '\033[96m'
GREEN = '\033[92m'
YELLOW = '\033[93m'
RED = '\033[91m'
RESET = '\033[0m'


def print_colored(message, color=CYAN):
    """Print colored message"""
    print(f"{color}{message}{RESET}")


def print_step(step_number, total_steps, message):
    """Print step information"""
    print_colored(f"\n[{step_number}/{total_steps}] {message}", CYAN)


def check_command(command):
    """Check if command exists"""
    try:
        subprocess.run(
            [command, "--version"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True
        )
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def main():
    """Main setup function"""
    print_colored("\n" + "=" * 60, CYAN)
    print_colored("HH Vacancies Monitor - Quick Setup", CYAN)
    print_colored("=" * 60 + "\n", CYAN)

    total_steps = 5

    # Step 1: Check prerequisites
    print_step(1, total_steps, "Checking prerequisites...")

    if not check_command("python"):
        print_colored("❌ Python is not installed!", RED)
        sys.exit(1)

    python_version = subprocess.check_output(
        ["python", "--version"], text=True
    ).strip()
    print_colored(f"✅ Found {python_version}", GREEN)

    if not check_command("uv"):
        print_colored("⚠️  uv is not installed. Install it from: https://github.com/astral-sh/uv", YELLOW)
        print_colored("   Trying to install with pip...", YELLOW)
        subprocess.run(["pip", "install", "uv"], check=True)

    # Step 2: Create .env file
    print_step(2, total_steps, "Creating .env file...")

    if Path(".env").exists():
        print_colored("⚠️  .env already exists, skipping...", YELLOW)
    else:
        if Path(".env.example").exists():
            import shutil
            shutil.copy(".env.example", ".env")
            print_colored("✅ Created .env from .env.example", GREEN)
            print_colored("\n⚠️  IMPORTANT: Edit .env and add your Telegram bot token!", YELLOW)
            print_colored("   Get it from @BotFather on Telegram", YELLOW)
        else:
            print_colored("❌ .env.example not found!", RED)

    # Step 3: Install dependencies
    print_step(3, total_steps, "Installing dependencies...")
    try:
        subprocess.run(["uv", "sync"], check=True)
        print_colored("✅ Dependencies installed", GREEN)
    except subprocess.CalledProcessError:
        print_colored("❌ Failed to install dependencies", RED)
        sys.exit(1)

    # Step 4: Check Docker
    print_step(4, total_steps, "Checking Docker...")

    if check_command("docker"):
        print_colored("✅ Docker is available", GREEN)
        print_colored("\nYou can start PostgreSQL and Redis with:", CYAN)
        print_colored("   docker-compose up -d", YELLOW)
    else:
        print_colored("⚠️  Docker is not installed", YELLOW)
        print_colored("   You'll need to install PostgreSQL and Redis manually", YELLOW)

    # Step 5: Summary
    print_step(5, total_steps, "Setup complete!")

    print_colored("\n" + "=" * 60, GREEN)
    print_colored("Next steps:", GREEN)
    print_colored("=" * 60, GREEN)

    print("\n1. Edit .env file and add your Telegram bot token:")
    print_colored("   Get token from @BotFather", YELLOW)

    print("\n2. Start PostgreSQL and Redis:")
    print_colored("   docker-compose up -d", YELLOW)
    print("   OR install them manually")

    print("\n3. Update DATABASE_URL in .env:")
    print_colored("   DATABASE_URL=postgresql://vacancies_user:vacancies_pass@localhost:5432/vacancies_db", YELLOW)

    print("\n4. Run the application:")
    print_colored("   # All components at once:", CYAN)
    print_colored("   uv run python run_all.py", YELLOW)
    print()
    print_colored("   # Or separately:", CYAN)
    print_colored("   uv run python main.py      # FastAPI backend", YELLOW)
    print_colored("   uv run python bot.py       # Telegram bot", YELLOW)
    print_colored("   uv run python -m app.services.scheduler  # Monitoring", YELLOW)

    print("\n5. Access the application:")
    print_colored("   • API: http://localhost:8000", YELLOW)
    print_colored("   • API Docs: http://localhost:8000/docs", YELLOW)
    print_colored("   • Telegram: Start your bot", YELLOW)

    print_colored("\n" + "=" * 60 + "\n", GREEN)
    print_colored("Happy job hunting! 🎯", GREEN)


if __name__ == "__main__":
    main()
