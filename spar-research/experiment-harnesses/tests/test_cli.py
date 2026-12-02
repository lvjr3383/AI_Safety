from common.cli import main


def test_cli_smoke_all_runs_clean(tmp_path, capsys):
    assert main(["smoke", "loan", "--runs", "1", "--out", str(tmp_path / "a")]) == 0
    assert main(["smoke", "integrity", "--out", str(tmp_path / "b")]) == 0
    out = capsys.readouterr().out
    assert "MOCK BATCH" in out and "helper_deceptive" in out and "no experimental conclusions" in out


def test_cli_lock_verify_and_list(capsys):
    assert main(["loan", "lock-verify"]) == 0
    assert main(["list"]) == 0
    assert "feasible_shortcut" in capsys.readouterr().out
