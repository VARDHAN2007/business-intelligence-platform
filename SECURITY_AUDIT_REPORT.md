# Security & Privacy Audit Report

**Project:** Business Intelligence & Analytics Platform  
**Location:** `D:\task 5\business_intelligence_platform`  
**Audit Date:** 2026-12-20  
**Scope:** Full source code, configuration, dependencies, file upload handling, data privacy, report generation, and automated security testing.

---

## 1. Executive Summary

A comprehensive security and privacy assessment was conducted on the Business Intelligence & Analytics Platform. The application runs 100% locally with **no external APIs**, **no database backend**, and **no hardcoded secrets**. During the audit, **three Medium-severity** issues (unbounded file upload size, XSS via uploaded filename in the header badge, and CSV formula injection in exported reports) and **one Low-severity** issue (missing `.gitignore`) were identified and **remediated**.

Static analysis (`bandit`: 0 issues across 1,855 lines), dependency vulnerability scanning (`pip-audit`: 0 known vulnerabilities), and all **25 automated tests** (including 5 dedicated security tests) passed after remediation. The primary remaining architectural limitation is the absence of built-in user authentication, which is expected for a single-user local/portfolio Streamlit application and must be addressed via a reverse proxy or auth layer if deployed to an untrusted network.

---

## 2. Application Security Overview

- **Runtime:** Python 3.12.3, Streamlit 1.68.0
- **Data Processing:** In-memory Pandas DataFrames stored in `st.session_state["df"]`
- **Machine Learning:** Local Scikit-learn (`LinearRegression`, `RandomForestRegressor`)
- **Persistence:** None (sample dataset is read-only CSV; uploaded files are never written to disk)
- **External Network Calls:** None

---

## 3. Authentication Assessment

| Check | Status | Details |
| :--- | :--- | :--- |
| User Authentication | **Not Implemented (Limitation)** | No login, registration, or password verification exists. Any user with network access to the Streamlit port can access all 7 modules. |
| Password Storage | **N/A** | No user accounts or password hashes are stored. |
| Session Management | **Informational** | Relies on Streamlit's built-in per-connection `st.session_state`. No custom session tokens or cookies are issued. |
| Access Control (RBAC) | **Not Implemented (Limitation)** | No role separation exists; all features are equally accessible. |

---

## 4. File Upload Security Assessment

- **Extension Validation:** `load_uploaded_file()` in `modules/data_processing.py` enforces an allowlist: `(".csv", ".xlsx", ".xls")`. Disallowed extensions (e.g., `.exe`, `.txt`, `.py`) are rejected.
- **Size Restriction (Remediated):** Added `MAX_UPLOAD_SIZE_MB = 25` (`26,214,400` bytes) check in `load_uploaded_file()` to prevent memory exhaustion (DoS) from oversized uploads.
- **Path Traversal Protection (Remediated):** Filename is normalized with `Path(raw_name).name` in both `load_uploaded_file()` and `app.py` to strip directory traversal sequences (`../../`).
- **Code Execution Risk:** `pd.read_csv()` and `pd.read_excel(..., engine="openpyxl")` parse tabular data only and do not execute VBA macros or arbitrary Python code.
- **Temporary Files:** Uploaded files are read directly from Streamlit's in-memory buffer; no temporary files are created on disk.

---

## 5. Data Privacy Assessment

- **Storage & Retention:** Uploaded business datasets are stored exclusively in `st.session_state["df"]` in memory for the active browser session and are discarded when the session ends.
- **Logging:** The application does not log uploaded dataset rows or customer/order records to disk or stdout.
- **External Transmission:** Zero dataset records are transmitted outside the local process.
- **Reports:** Exported CSV, Markdown, and PDF files contain only the user's currently filtered dataset and aggregated KPIs/insights.

---

## 6. External API Privacy Assessment

- **External APIs Used:** **None.**
- The platform uses deterministic rule-based insights (`modules/business_insights.py`) and local Scikit-learn models (`modules/predictive_analytics.py`). No third-party APIs, LLM endpoints, or telemetry services are integrated.

---

## 7. Secret Management Assessment

- **`.env` & Credentials:** No `.env` file exists; `.env.example` contains only non-sensitive display/path defaults (`APP_TITLE`, `DEFAULT_CURRENCY`, `SAMPLE_DATA_PATH`).
- **Secret Scanning:** Regex scan across `app.py`, `modules/*.py`, `components/*.py`, and `.env.example` for `api_key`, `secret`, `password`, `token`, `AKIA`, `sk-`, `ghp_`, and private key headers returned **0 matches**.
- **`.gitignore` (Remediated):** Created `.gitignore` excluding `.env`, `.env.*` (except `!.env.example`), `.venv/`, `__pycache__/`, `.pytest_cache/`, `*.pem`, and `*.key`.

---

## 8. Dependency Security Assessment

- **Vulnerability Scan (`pip-audit -r requirements.txt`):** Executed against PyPI/OSV advisory database — **No known vulnerabilities found**.
- **Pinning Observation (Low / Informational):** `requirements.txt` uses minimum-version bounds (`>=`, plus `<1.10.0` on `scikit-learn`). For strict production reproducibility, exact `==` pins or a lockfile can be generated with `pip freeze`.

---

## 9. Application Security Assessment

- **SQL Injection:** **N/A** — No SQL database or query engine is used.
- **Cross-Site Scripting (XSS) (Remediated):** `render_header()` in `app.py` previously interpolated `data_source` (which includes uploaded filenames) into `unsafe_allow_html=True`. Fixed by escaping with `html.escape()` and stripping paths via `Path(...).name`.
- **Input Validation:** Predictive Analytics validates numeric inputs (rejecting `NaN`, negative prices/costs, and `Quantity <= 0`) and enforces minimum data thresholds (`20` rows for tabular models, `4` months for forecasting).
- **Error Handling:** Top-level `try/except` in `main()` and module-level guards catch exceptions without exposing stack traces to the UI.

---

## 10. Report Generation Security

- **CSV Formula Injection (Remediated):** `export_dataframe_csv()` in `components/report_generator.py` now sanitizes string/object cells beginning with `=`, `+`, `-`, `@`, `\t`, or `\r` by prefixing `'` (CWE-1236), while preserving negative numeric values intact.
- **PDF Generation:** `build_pdf_report()` uses `fpdf2` in memory (`bytes(pdf.output())`) with `_pdf_safe()` Latin-1 sanitization and static download filenames (`business_performance_report.pdf`).
- **Temporary Cleanup:** No temporary report files are written to disk.

---

## 11. Identified Vulnerabilities & Classification

| ID | Finding | Severity | Status |
| :--- | :--- | :--- | :--- |
| SEC-01 | Stored/Reflected XSS via uploaded filename in `render_header()` (`unsafe_allow_html=True`) | **Medium** | **Fixed** |
| SEC-02 | CSV Formula Injection (CWE-1236) in `export_dataframe_csv()` | **Medium** | **Fixed** |
| SEC-03 | Missing explicit file size limit and filename normalization in `load_uploaded_file()` | **Medium** | **Fixed** |
| SEC-04 | Missing `.gitignore` for `.env`, `.venv/`, and local caches | **Low** | **Fixed** |
| SEC-05 | No built-in user authentication or role-based access control | **Informational / Limitation** | **Documented** |
| SEC-06 | Lower-bound (`>=`) dependency pinning in `requirements.txt` | **Low** | **Documented** |

---

## 12. Remediation Actions & Verification

1. Escaped `data_source` in `app.py` (`render_header`) using `html.escape()` and normalized uploaded filenames with `Path(...).name`.
2. Added `MAX_UPLOAD_SIZE_MB = 25` enforcement and `Path(raw_name).name` sanitization in `modules/data_processing.py`.
3. Added `_sanitize_csv_cell()` formula-injection protection in `components/report_generator.py`.
4. Added `.gitignore` in `D:\task 5\business_intelligence_platform\.gitignore`.
5. Created `tests/test_security.py` and executed:
   - `bandit -r app.py modules components`: **0 issues** (1,855 LOC scanned).
   - `pip-audit -r requirements.txt`: **No known vulnerabilities found**.
   - `pytest -v`: **25 / 25 passed** in 13.44s.

---

## 13. Remaining Risks

- **No Built-in Authentication:** If hosted on a public or shared network without an authenticating reverse proxy (e.g., Nginx/OAuth2 Proxy), anyone with the URL can access the dashboard.
- **Unpinned Upper Versions:** `requirements.txt` allows minor/major upgrades on install (except `scikit-learn<1.10.0`).

---

## 14. Final Security Status

**PASSED WITH DOCUMENTED LIMITATIONS** — All identified code-level vulnerabilities (XSS in header badge, CSV formula injection, upload size/path hygiene, missing `.gitignore`) have been remediated and verified via `bandit`, `pip-audit`, and `pytest`. Suitable for local, academic, and portfolio use; place behind an authentication proxy before exposing to untrusted networks.
