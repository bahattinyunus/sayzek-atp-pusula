from pusula.cli import main


def test_cli_demo_commands_succeed() -> None:
    for cmd in (["demo"], ["swap-c"], ["ew"], ["swarm"], ["eoir"], ["tactical"], ["roadmap"]):
        assert main(cmd) == 0
