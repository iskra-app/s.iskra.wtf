import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parent
A = "ab" * 32
B = "CD:" * 31 + "CD"
NORMAL = "AB:" * 31 + "AB"


class AssetLinksTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / "scripts").mkdir()
        for name in ("set-assetlinks-cert.sh", "assetlinks.py"):
            shutil.copy(SCRIPTS / name, root / "scripts")
        self.script = root / "scripts/set-assetlinks-cert.sh"
        self.links = root / ".well-known/assetlinks.json"
        self.links.parent.mkdir()
        self.release = root / "release.json"
        self.release.write_text(json.dumps({"schema": 1, "signingCertSha256": A}))
        self.statement = {
            "relation": ["delegate_permission/common.handle_all_urls"],
            "target": {"namespace": "android_app", "package_name": "wtf.iskra", "sha256_cert_fingerprints": []},
        }
        self.other = {"relation": ["other"], "target": {"namespace": "web", "site": "https://example.org"}}
        self.links.write_text(json.dumps([self.other, self.statement]))

    def run_script(self, *args, ok=True):
        before = self.links.read_bytes()
        result = subprocess.run(["sh", self.script, *args], capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        if not ok or "--check" in args:
            self.assertEqual(self.links.read_bytes(), before)

    def test_release_and_other_associations(self):
        self.run_script("--check", A, ok=False)
        self.run_script("--release", self.release, B, ok=False)
        self.run_script("--release", self.release, A, NORMAL)
        self.statement["target"]["sha256_cert_fingerprints"] = [NORMAL]
        self.assertEqual(json.loads(self.links.read_text()), [self.other, self.statement])
        self.run_script("--check", "--release", self.release, A)
        self.run_script("--check", B, ok=False)

    def test_rotation(self):
        self.run_script(A)
        self.run_script(B, ok=False)
        self.run_script(B, A)
        self.run_script("--check", B, ok=False)
        self.run_script("--check", NORMAL, B)
        self.run_script("--replace", B)
        self.run_script("--check", B)

    def test_invalid_fingerprints(self):
        self.run_script(ok=False)
        for value in ("", "ab", A + "0", B + "\n", B + "\n" + NORMAL, "0:" + B, A[:-1] + "z"):
            with self.subTest(value=value):
                self.run_script(value, ok=False)

    def test_refuse_ambiguous_documents(self):
        for value in ("{", "[]", json.dumps([self.other]), json.dumps([self.statement] * 2)):
            self.links.write_text(value)
            self.run_script(A, ok=False)
        self.links.write_text(json.dumps([self.statement]))
        self.release.write_text('{"schema": 1, "signingCertSha256": null, "signingCertSha256": "' + A + '"}')
        self.run_script("--release", self.release, A, ok=False)


if __name__ == "__main__":
    unittest.main()
