"""Run real curses and subprocesses against local fake Slurm commands."""
import fcntl
import os
import pty
import select
import struct
import subprocess
import tempfile
import termios
import time
import unittest
from pathlib import Path

from test_slurmtop import SCRIPT


FAKE = r'''#!/usr/bin/env python3
import os, pwd, sys, time
from pathlib import Path

command = Path(sys.argv[0]).name
user = pwd.getpwuid(os.geteuid()).pw_name
if command == "sinfo":
    print("node001|MIXED|2/2/0/4|65536|32768")
elif command == "squeue":
    if sys.argv[-1].startswith("--Format="):
        print("123456789_512  cpu=4,mem=1G")
    else:
        state = sys.argv[sys.argv.index("-t")+1]
        fields = {"%i":"123456789_512", "%A":"42", "%u":user, "%P":"cpu",
                  "%T":state,"%M":"00:30","%D":"1","%C":"4","%S":"start",
                  "%R":"node001","%j":"task|name"}
        print("\x1f".join(fields[key] for key in sys.argv[-1].split("\x1f")))
elif command == "sstat":
    assert sys.argv[5] == "42"
    if os.environ.get("BLOCK"):
        Path(os.environ["BLOCK"]).write_text(str(os.getpid()))
        time.sleep(5)
    print("42.batch|00:03|1M|2M|4|gres/gpuutil=80,gres/gpumem=1G,mem=4M")
'''


class TerminalTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        for command in ("sinfo", "squeue", "sstat"):
            path = self.directory / command
            path.write_text(FAKE)
            path.chmod(0o700)
        self.env = dict(os.environ, TERM="xterm-256color",
                        PATH=str(self.directory) + os.pathsep + os.environ["PATH"])
        self.env.pop("BLOCK", None)

    def start(self, *args):
        self.master, slave = pty.openpty()
        self.addCleanup(os.close, self.master)
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 30, 180, 0, 0))
        self.proc = subprocess.Popen([SCRIPT, *args], env=self.env, stdin=slave,
                                     stdout=slave, stderr=slave)
        os.close(slave)
        self.addCleanup(self.proc.wait)
        self.addCleanup(self.proc.kill)
        self.output = b""

    def expect(self, token):
        deadline = time.monotonic() + 3
        while token not in self.output and time.monotonic() < deadline:
            if select.select([self.master], [], [], 0.1)[0]:
                try:
                    self.output += os.read(self.master, 65536)
                except OSError:
                    break
        self.assertIn(token, self.output)
        self.output = b""

    def quit(self):
        os.write(self.master, b"q")
        self.assertEqual(self.proc.wait(timeout=2), 0)

    def test_slow_stats_do_not_block_details_or_quit(self):
        marker = self.directory / "started"
        self.env["BLOCK"] = str(marker)
        self.start()
        self.expect(b"123456789_512")
        for _ in range(100):
            if marker.exists():
                break
            time.sleep(0.01)
        self.assertTrue(marker.exists())
        os.write(self.master, b"\t\n")
        self.expect(b"JOB DETAILS")
        self.quit()
        with self.assertRaises(ProcessLookupError):
            os.kill(int(marker.read_text()), 0)

    def test_queued_filter(self):
        self.start("-q", "--no-color")
        self.expect(b"task|name")
        os.write(self.master, b"p")
        self.expect(b"Partition filter")
        time.sleep(0.15)
        os.write(self.master, b"cpu\n")
        self.expect(b"partition=cpu")
        self.quit()

    def test_collector_client(self):
        subprocess.run([SCRIPT, "--collect", self.directory, "--once"],
                       env=self.env, check=True, timeout=5)
        self.start("-r", "--snapshot", self.directory)
        self.expect(b"GPUMEM")
        self.quit()
