from pathlib import Path
import os
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

_test_dir = Path(tempfile.mkdtemp(prefix="aas-tests-"))
os.environ["STUDIO_DB_PATH"] = str(_test_dir / "studio.db")
os.environ["STUDIO_OUTPUT_DIR"] = str(_test_dir / "outputs")
