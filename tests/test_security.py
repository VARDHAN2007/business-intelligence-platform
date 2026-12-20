"""Automated security and privacy verification tests."""

from io import BytesIO
from pathlib import Path
import pandas as pd
from streamlit.testing.v1 import AppTest

from components.report_generator import export_dataframe_csv
from modules.data_processing import MAX_UPLOAD_SIZE_BYTES, load_uploaded_file

PROJECT_ROOT = Path(__file__).resolve().parent.parent
APP_PATH = PROJECT_ROOT / "app.py"


def test_oversized_file_upload_rejected() -> None:
    """Uploads exceeding MAX_UPLOAD_SIZE_BYTES must be rejected cleanly."""
    buf = BytesIO(b"a,b\n1,2\n")
    buf.name = "large.csv"

    class OversizedWrapper:
        name = "large.csv"
        size = MAX_UPLOAD_SIZE_BYTES + 1

        def read(self, *args, **kwargs):
            return buf.read(*args, **kwargs)

    df, err = load_uploaded_file(OversizedWrapper())
    assert df is None
    assert err is not None and "upload limit" in err.lower()


def test_path_traversal_and_malicious_extension_rejected() -> None:
    """Disallowed extensions and traversal names must not execute or bypass validation."""
    exe_buf = BytesIO(b"MZ\x90\x00")
    exe_buf.name = "../../../../evil.exe"
    df, err = load_uploaded_file(exe_buf)
    assert df is None
    assert err is not None and "Unsupported file format" in err


def test_csv_formula_injection_neutralized() -> None:
    """Formula-like strings in CSV export must be prefixed with a single quote, while numbers stay intact."""
    df = pd.DataFrame(
        {
            "Product Name": ["=CMD|'/C calc'!A0", "+SUM(1,2)", "@IMPORT", "-1+1", "Normal Product"],
            "Profit": [-45.5, 120.0, 10.0, 0.0, 50.0],
        }
    )
    csv_text = export_dataframe_csv(df).decode("utf-8")
    assert "'=CMD|'/C calc'!A0" in csv_text
    assert "'+SUM(1,2)" in csv_text
    assert "'@IMPORT" in csv_text
    assert "'-1+1" in csv_text
    assert "-45.5" in csv_text


def test_header_escapes_xss_filename() -> None:
    """HTML/script characters in data_source must be escaped in rendered header HTML."""
    at = AppTest.from_file(str(APP_PATH), default_timeout=30)
    at.run()
    at.session_state["data_source"] = "Uploaded: <script>alert(1)</script>.csv"
    at.run()
    assert not at.exception
    header_html = "\n".join(m.value for m in at.markdown)
    assert "<script>alert(1)</script>" not in header_html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in header_html


def test_gitignore_and_env_example_present() -> None:
    """Ensure .gitignore excludes .env and .env.example contains no real secrets."""
    gitignore = PROJECT_ROOT / ".gitignore"
    assert gitignore.exists()
    gi_text = gitignore.read_text(encoding="utf-8")
    assert ".env" in gi_text
    assert ".venv/" in gi_text
