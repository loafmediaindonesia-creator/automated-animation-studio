from pathlib import Path
import os
import tempfile

_test_dir = Path(tempfile.mkdtemp(prefix="aas-tests-"))
os.environ["STUDIO_DB_PATH"] = str(_test_dir / "studio.db")
os.environ["STUDIO_OUTPUT_DIR"] = str(_test_dir / "outputs")
