"""
Setup and validation script for MP Police FIR Scraper
Run this first to ensure everything is installed correctly
"""

import subprocess
import sys
from pathlib import Path
import json

_HERE = Path(__file__).resolve().parent
_REPO_DIR = _HERE.parent
if str(_REPO_DIR) not in sys.path:
    sys.path.append(str(_REPO_DIR))
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))
from paths import LINKS_FILE

# Avoid UnicodeEncodeError on legacy (non-UTF-8) Windows consoles / redirected output
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(errors="replace")
    except Exception:
        pass

def check_python_version():
    """Check Python version"""
    print("🔍 Checking Python version...")
    version = sys.version_info
    print(f"   Python {version.major}.{version.minor}.{version.micro}")
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("   ❌ Python 3.8+ required")
        return False
    print("   ✓ OK")
    return True


def install_dependencies():
    """Install Python packages"""
    print("\n📦 Installing dependencies...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "-r", str(_HERE / "requirements.txt")])
        print("   ✓ Packages installed")
        return True
    except Exception as e:
        print(f"   ❌ Installation failed: {e}")
        return False


def check_google_chrome():
    """Verify installed Google Chrome is available."""
    print("\n🌐 Checking Google Chrome...")
    try:
        from browser_launcher import find_chrome_executable

        chrome_path = find_chrome_executable()
        if not chrome_path:
            print("   ❌ Google Chrome not found")
            print("   Install Google Chrome or add chrome.exe to PATH")
            return False
        print(f"   ✓ Chrome found: {chrome_path}")
        return True
    except Exception as e:
        print(f"   ❌ Chrome check failed: {e}")
        return False


def create_config_template():
    """Create config file if not exists"""
    print("\n⚙️  Checking configuration...")
    config_path = _HERE / "config.json"
    
    if config_path.exists():
        print(f"   ✓ {config_path} exists")
        with open(config_path) as f:
            config = json.load(f)
            print(f"   - District: {config.get('district')}")
            print(f"   - Date Range: {config.get('start_date')} to {config.get('end_date')}")
    else:
        print(f"   Creating {config_path}...")
        default_config = {
            "start_date": "2024-01-01",
            "end_date": "2024-01-31",
            "district": "Indore"
        }
        with open(config_path, 'w') as f:
            json.dump(default_config, f, indent=2)
        print(f"   ✓ Created {config_path}")


def test_import():
    """Test if modules import correctly"""
    print("\n✅ Testing imports...")
    try:
        from playwright.sync_api import sync_playwright
        print("   ✓ Playwright imported successfully")
        return True
    except ImportError as e:
        print(f"   ❌ Import failed: {e}")
        return False


def show_next_steps():
    """Show next steps"""
    print("\n" + "="*60)
    print("✓ Setup Complete!")
    print("="*60)
    print("\n📋 Next Steps:\n")
    print("1. Edit config.json with your search parameters:")
    print("   - start_date: YYYY-MM-DD")
    print("   - end_date: YYYY-MM-DD")
    print("   - district: Default district name\n")
    print("2. First run requires manual OTP login:")
    print("   python scraper.py\n")
    print(f"3. Check {LINKS_FILE} for extracted URLs\n")

    print("="*60)


def main():
    """Run setup"""
    print("🚀 MP Police FIR Scraper - Setup\n")
    print("="*60)
    
    checks = [
        ("Python version", check_python_version),
        ("Dependencies", install_dependencies),
        ("Google Chrome", check_google_chrome),
        ("Module imports", test_import),
    ]
    
    results = []
    for name, check_func in checks:
        try:
            result = check_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n❌ {name} failed: {e}")
            results.append((name, False))
    
    create_config_template()
    
    # Summary
    print("\n" + "="*60)
    print("📊 Setup Summary:")
    print("="*60)
    for name, result in results:
        status = "✓" if result else "❌"
        print(f"{status} {name}")
    
    all_passed = all(result for _, result in results)
    
    if all_passed:
        show_next_steps()
        return 0
    else:
        print("\n⚠️  Some checks failed. Please review errors above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
