import pytest
from pathlib import Path

@pytest.fixture
def data_dir(tmp_path):
    contacts = tmp_path / "contacts"
    contacts.mkdir()
    calls = tmp_path / "calls"
    calls.mkdir()
    return tmp_path
