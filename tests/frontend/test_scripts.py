"""Tests for the JavaScript of the recipe page, run by Node.js."""

from pathlib import Path
import shutil
import subprocess

import pytest


def test_page_scripts() -> None:
    """The tests in page.test.mjs pass."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js is not installed")
    result = subprocess.run(
        [node, "--test", str(Path(__file__).with_name("page.test.mjs"))],
        capture_output=True,
        check=False,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
