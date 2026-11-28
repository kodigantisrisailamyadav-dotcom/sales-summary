"""
Main Application Entry Point for Sales Summary Reporter (Project #83)
GreenFuture Hack | Domain: Small Business & Retail
"""
import sys
from pathlib import Path

# Ensure src module is discoverable
PROJECT_ROOT = Path(__file__).resolve().parent
SRC_DIR = PROJECT_ROOT / "src"
DATA_DIR = PROJECT_ROOT / "data"
EXPORTS_DIR = PROJECT_ROOT / "exports"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from cli import SalesReporterCLI

def main():
    try:
        app = SalesReporterCLI(
            data_dir=str(DATA_DIR),
            export_dir=str(EXPORTS_DIR)
        )
        app.run()
    except KeyboardInterrupt:
        print("\n\nApplication interrupted by user. Exiting cleanly...")
        sys.exit(0)
    except Exception as e:
        print(f"\n[Fatal Error]: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
