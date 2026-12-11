import sys
from pathlib import Path

SERVICE_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = SERVICE_DIR.parent
sys.path.insert(0, str(SERVICE_DIR))
