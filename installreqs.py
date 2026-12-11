import subprocess
import sys
from pathlib import Path

requirements = Path(__file__).resolve().parent / "requirements.txt"
subprocess.check_call([
    sys.executable, "-m", "pip", "install", "--upgrade", "-r", str(requirements)
])
