import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
os.environ.setdefault("AEGIS_AUDIT_DB", os.path.join(tempfile.mkdtemp(), "test_audit.db"))
