"""Run the packaged launcher with a recording stand-in for the desktop binary."""
from pathlib import Path
import os
import subprocess
import tempfile
import unittest


class LauncherTest(unittest.TestCase):
    def test_launch_matches_direct_execution(self):
        spec = (Path(__file__).resolve().parents[1] / "nowledge-mem.spec").read_text()
        marker = 'cat << \'EOF\' > "%{buildroot}/usr/bin/nowledge-mem"\n'
        launcher = spec.split(marker, 1)[1].split("\nEOF\n", 1)[0]
        key = "WEBKIT_DISABLE_DMABUF_RENDERER"
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
            binary = Path(tmp) / "desktop"
            binary.write_text('#!/bin/sh\nprintf "%s\\n" "${WEBKIT_DISABLE_DMABUF_RENDERER-unset}" "$@"\n')
            binary.chmod(0o755)
            wrapper = Path(tmp) / "launcher"
            wrapper.write_text(launcher.replace("/usr/libexec/nowledge-mem", '"$TEST_BINARY"') + "\n")
            args = ["--autostart", "nowledge://open/a b", ""]
            for value in [None, "0", "1", ""]:
                with self.subTest(value=value):
                    env = dict(os.environ, TEST_BINARY=str(binary))
                    env.pop(key, None)
                    if value is not None:
                        env[key] = value
                    direct = subprocess.check_output([binary, *args], env=env)
                    menu = subprocess.check_output(["sh", wrapper, *args], env=env)
                    self.assertEqual(direct, menu)


if __name__ == "__main__":
    unittest.main()
