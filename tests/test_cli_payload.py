"""Build the split packages against small upstream file trees."""
from pathlib import Path
import subprocess
import tempfile
import unittest


class CliPayloadTest(unittest.TestCase):
    def build(self, tmp, tui=False, cli=True):
        spec = (Path(__file__).resolve().parents[1] / "nowledge-mem.spec").read_text()
        prefix, rest = spec.split('RPM_FILE=""', 1)
        fixture = """
mkdir -p usr/bin usr/share/applications usr/share/icons/hicolor/32x32/apps
touch usr/bin/nowledge-mem "usr/share/applications/Nowledge Mem.desktop"
touch usr/share/icons/hicolor/32x32/apps/mem.png
backend="usr/lib/Nowledge Mem/_up_/rust-backend"
mkdir -p "$backend/web-dist"
for name in browse-now cloudflared nmem-server libpdfium.so .gitkeep nmem-legacy-graph-reader; do
    touch "$backend/$name"
done
"""
        if cli:
            fixture += 'touch "$backend/nmem"\n'
        if tui:
            fixture += 'touch "$backend/nmem-tui"\n'
        path = tmp / "fixture.spec"
        path.write_text(prefix + fixture + "%build" + rest.split("%build", 1)[1])
        return subprocess.run(
            ["rpmbuild", "-bb", "--nodeps", "--define", f"_topdir {tmp}",
             "--define", "_unitdir /usr/lib/systemd/system",
             "--define", "_userunitdir /usr/lib/systemd/user", path],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        )

    def test_tui_follows_payload(self):
        for tui in (False, True):
            with self.subTest(tui=tui), tempfile.TemporaryDirectory(dir=Path.cwd()) as work:
                tmp = Path(work)
                result = self.build(tmp, tui=tui)
                self.assertEqual(result.returncode, 0, result.stdout)
                rpm, = tmp.glob("RPMS/*/nowledge-mem-cli-*.rpm")
                files = subprocess.check_output(["rpm", "-qpl", rpm], text=True).splitlines()
                for base in ("/usr/bin/", "/usr/lib/Nowledge Mem/_up_/rust-backend/"):
                    self.assertIn(base + "nmem", files)
                    self.assertEqual(base + "nmem-tui" in files, tui)
                if not tui:
                    provides = subprocess.check_output(["rpm", "-qp", "--provides", rpm], text=True)
                    self.assertNotIn("nmem-tui", provides)

    def test_cli_required(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as work:
            result = self.build(Path(work), cli=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("/usr/bin/nmem", result.stdout)


if __name__ == "__main__":
    unittest.main()
