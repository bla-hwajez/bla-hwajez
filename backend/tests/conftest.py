"""Les tests tournent sans Gemini (mode hors ligne) et avec un journal jetable."""
import os
import tempfile

os.environ["GEMINI_API_KEY"] = ""
os.environ["GOOGLE_API_KEY"] = ""
os.environ.setdefault("JOURNAL_DB", os.path.join(tempfile.mkdtemp(), "journal_test.db"))
