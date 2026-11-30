import os
import subprocess
import unittest
from pathlib import Path

HELLO = Path(__file__).resolve().parents[1] / "packages/hello/bin/hello"

class Hello(unittest.TestCase):
    def run_hello(self, *args, data=b""):
        return subprocess.run([HELLO, *args], input=data, capture_output=True,
                              env={**os.environ, "GH_TOKEN":"deliberately-not-a-token"})

    def test_greeting(self):
        self.assertEqual(self.run_hello().stdout, b"Hello from Kern!\n")
        self.assertEqual(self.run_hello("World").stdout, b"Hello, World!\n")

    def test_help_includes_runnable_examples_outside_kern(self):
        help_text = subprocess.check_output([HELLO, "--help"], env={"PATH": os.defpath})
        self.assertIn(b"hello World", help_text)
        self.assertIn(b"| hello --stdin", help_text)

    def test_streams(self):
        self.assertEqual(self.run_hello("--stdin", data=b"a\x00\xff").stdout,b"a\x00\xff")
        self.assertEqual(self.run_hello("--args", "a b","", "--help").stdout,b"a b\x00\x00--help\x00")
        self.assertEqual(self.run_hello("--args").stdout, b"")

    def test_status(self):
        for value in [0,7,125]:
            self.assertEqual(self.run_hello("--exit-code",str(value)).returncode,value)
        for value in ["126","-1","no", "1000000000000000"]:
            self.assertNotEqual(self.run_hello("--exit-code",value).returncode,0)

    def test_environment(self):
        result=self.run_hello("--env")
        self.assertIn(b"KERN_PACKAGE_ID=", result.stdout)
        self.assertNotIn(b"deliberately-not-a-token", result.stdout)
        self.assertTrue(all(s.startswith(b"KERN_") for s in result.stdout.splitlines()))

    def test_paths(self):
        result = self.run_hello("--paths")
        self.assertEqual(result.returncode, 0)
        self.assertIn(f"cwd={Path.cwd()}\n".encode(), result.stdout)
