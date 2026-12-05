import tempfile

import pytest


@pytest.fixture(autouse=True)
def _contain_sandbox_tempdirs(tmp_path_factory, monkeypatch):
    """Keep agent workspaces / beacon spools created by tests inside pytest's tmp area."""
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path_factory.mktemp("sandbox_tmp")))
