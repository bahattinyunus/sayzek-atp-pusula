from pathlib import Path

from pusula.cli import main


def test_cli_demo_commands_succeed() -> None:
    for cmd in (
        ["demo"],
        ["swap-c"],
        ["ew"],
        ["swarm"],
        ["eoir"],
        ["tactical"],
        ["telemetry"],
        ["marl"],
        ["assess"],
        ["vision2035"],
        ["health"],
        ["cyber"],
        ["route"],
        ["phm"],
        ["fedavg"],
        ["roadmap"],
    ):
        assert main(cmd) == 0


def test_cli_dashboard_command(tmp_path: Path) -> None:
    out_file = tmp_path / "dash.html"
    assert main(["dashboard", "--output", str(out_file)]) == 0
    assert out_file.exists()
