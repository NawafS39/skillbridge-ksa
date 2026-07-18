"""Smoke test: dashboard/app.py must import cleanly (bare mode -- Streamlit
tolerates import without a running script context) without raising. The
module guards its `main()` call with `if __name__ == "__main__"`, so a plain
`importlib.import_module` only executes the top-level `st.set_page_config`
call, not the full tab-rendering logic.
"""
from __future__ import annotations

import importlib


def test_dashboard_app_imports():
    module = importlib.import_module("dashboard.app")
    assert module is not None
    assert hasattr(module, "main")
