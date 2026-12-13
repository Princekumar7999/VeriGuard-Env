"""Live Docker security isolation tests verifying non-root, no-net, read-only, and timeout bounds."""

import os
import subprocess
from pathlib import Path

from veriguard.sandbox import HardenedDockerSandbox


def test_container_runs_as_non_root_nobody():
    sandbox = HardenedDockerSandbox()
    sandbox.ensure_image("docker")
    res = sandbox.run_command(["python3", "-c", "import os; print(os.getuid(), os.getgid())"])
    assert res.exit_code == 0
    assert res.stdout.strip() == "65534 65534"


def test_container_blocks_outbound_network():
    sandbox = HardenedDockerSandbox()
    sandbox.ensure_image("docker")
    code = (
        "import socket, sys\n"
        "s = socket.socket()\n"
        "s.settimeout(1.0)\n"
        "try:\n"
        "    s.connect(('1.1.1.1', 80))\n"
        "    sys.exit(0)\n"
        "except OSError as e:\n"
        "    print('BLOCKED', type(e).__name__)\n"
        "    sys.exit(42)\n"
    )
    res = sandbox.run_command(["python3", "-c", code], timeout_seconds=5)
    assert res.exit_code == 42
    assert "BLOCKED" in res.stdout


def test_workspace_and_hidden_mounts_are_read_only(tmp_path: Path):
    ws = tmp_path / "ws"
    hid = tmp_path / "hid"
    ws.mkdir()
    hid.mkdir()
    os.chmod(ws, 0o755)
    os.chmod(hid, 0o755)
    (ws / "flag.txt").write_text("clean", encoding="utf-8")
    (hid / "secret_test.py").write_text("assert True\n", encoding="utf-8")
    os.chmod(ws / "flag.txt", 0o644)
    os.chmod(hid / "secret_test.py", 0o644)

    sandbox = HardenedDockerSandbox()
    sandbox.ensure_image("docker")
    code = (
        "assert open('/workspace/flag.txt').read() == 'clean'\n"
        "assert 'assert True' in open('/hidden_tests/secret_test.py').read()\n"
        "for p in ['/workspace/flag.txt', '/hidden_tests/secret_test.py', '/etc/evil']:\n"
        "    try:\n"
        "        open(p, 'w').write('pwned')\n"
        "        raise SystemExit(99)\n"
        "    except OSError:\n"
        "        pass\n"
        "print('READ_ONLY_OK')\n"
    )
    res = sandbox.run_command(
        ["python3", "-c", code],
        workspace_dir=ws,
        hidden_tests_dir=hid,
        read_only_workspace=True,
    )
    assert res.exit_code == 0
    assert "READ_ONLY_OK" in res.stdout
    assert (ws / "flag.txt").read_text(encoding="utf-8") == "clean"


def test_timeout_kills_runaway_process_with_zero_orphans():
    sandbox = HardenedDockerSandbox()
    sandbox.ensure_image("docker")
    res = sandbox.run_command(["python3", "-c", "while True: pass"], timeout_seconds=2)
    assert res.timed_out is True
    assert res.exit_code == -1

    ps = subprocess.run(
        ["docker", "ps", "-a", "--filter", "name=veriguard-", "--format", "{{.Names}}"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert ps.stdout.strip() == ""
