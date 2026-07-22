import sys
from pathlib import Path

PROJECT_PARENT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_PARENT))
