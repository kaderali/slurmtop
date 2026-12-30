import unittest
from unittest import mock

from test_slurmtop import job, slurmtop as app


class RegressionTests(unittest.TestCase):
    def test_units_and_time(self):
        self.assertEqual(app.parse_memory("1024"), 1)
        self.assertEqual(app.parse_memory("1.5GB"), 1572864)
        self.assertIsNone(app.parse_memory("Unknown"))
        self.assertEqual(app.parse_slurm_time("1-02:00:03.5"), 93603.5)
        self.assertIsNone(app.parse_slurm_time("INVALID"))

    def test_node_states(self):
        for state, expected in [("mixed", "##.!"), ("draining*", "##DD"),
                                ("DOWN", "XXXX"), ("maint", "MMMM")]:
            node = app.Node("n", state, 2, 1, 1, 4)
            self.assertEqual(app.node_core_string(node), expected)

    @mock.patch.object(app.os, "geteuid", return_value=0)
    def test_mixed_steps(self, uid):
        output = ("123.batch|00:02|1M|3M|2|mem=5M|\n"
                  "123.0|00:03|4M|7M|2||\n")
        current = job()
        with mock.patch.object(app, "run_command_result", return_value=(output, "", 0)):
            app.read_job_statistics([current])
        self.assertEqual(current.mem_total_kib, 13 * 1024)
        self.assertEqual(current.max_rss_kib, 7 * 1024)
        self.assertEqual(current.mem_per_cpu_kib, 13 * 256)
        self.assertEqual(current.cpu_percent, 25)

    def test_missing_last(self):
        a, b = job("10"), job("2")
        b.cpu_percent = 0
        for reverse in [True, False]:
            self.assertEqual(app.sort_jobs([a, b], "cpu", reverse), [b, a])
        self.assertEqual(app.sort_jobs([a, b], "jobid", False), [b, a])


class DataTests(unittest.TestCase):
    def test_nodes_memory_order_and_duplicates(self):
        lines = ("node10|IDLE|0/4/0/4|1024|N/A\n"
                 "node2|MIXED|1/3/0/4|1024|768\n" * 2)
        with mock.patch.object(app, "run_command", return_value=lines):
            nodes = app.read_nodes()
        self.assertEqual([n.name for n in nodes], ["node2", "node10"])
        self.assertEqual(nodes[0].free_mib, 768)
        self.assertIsNone(nodes[1].free_mib)

    def test_queue_and_reservation_queries(self):
        row = app.SEPARATOR.join("1_3 4 alice cpu* RUNNING 00:01 1 4 start n a|b".split())
        with mock.patch.object(app, "run_command", side_effect=[row, "1_3  cpu=4,mem=1G"]) as run:
            jobs = app.read_jobs("RUNNING")
            self.assertEqual(run.call_count, 1)
            self.assertEqual(jobs[0].name, "a|b")
            self.assertEqual(jobs[0].partition, "cpu")
            self.assertEqual(app.read_reservations("RUNNING"), {"1_3": 1048576})
            self.assertNotIn("--jobs", " ".join(run.call_args.args[0]))

    def test_sort_pending(self):
        a, b = job("1"), job("2", cpus=8)
        a.state = b.state = "PENDING"
        a.mem_reserved_kib, b.mem_reserved_kib = 100, 200
        for field in ("memory", "cpu"):
            self.assertEqual(app.sort_jobs([a, b], field, True), [b, a])

    def test_gpu_and_cpu_delta(self):
        a, b = job(), job()
        app.apply_statistics([a], "123.0|00:02|1K|2K|2|mem=2K", True)
        app.apply_statistics([b], "123.0|00:12|1K|2K|2|gres/gpuutil=180,gres/gpumem=2G", True)
        a.sampled, b.sampled = 100, 110
        app.update_cpu(b, a)
        self.assertTrue(b.interval_cpu)
        self.assertEqual(b.cpu_percent, 50)
        self.assertEqual(b.gpu_percent, 180)
        self.assertEqual(b.gpu_mem_kib, 2097152)
        self.assertIsNone(a.gpu_percent)

    def test_cpu_resets_and_step_changes(self):
        a, b = job(), job()
        a.sampled, b.sampled = 1, 2
        a.cpu_seconds, b.cpu_seconds = 10, 5
        app.update_cpu(b, a)
        self.assertFalse(b.interval_cpu)
        b.cpu_seconds, b.steps = 15, ("new",)
        app.update_cpu(b, a)
        self.assertFalse(b.interval_cpu)

    @mock.patch.object(app.os, "geteuid", return_value=0)
    def test_remember_capability_and_skip_array_expressions(self, uid):
        caps = app.Capabilities()
        responses = [("", "Invalid field requested: TRESUsageInTot", 1),
                     ("", "", 0), ("", "", 0)]
        with mock.patch.object(app, "run_command_result", side_effect=responses) as run:
            for _ in range(2):
                app.read_job_statistics([job(), job(), job("12_[1-5]")], caps)
        self.assertEqual(run.call_count, 3)
        self.assertEqual(run.call_args.args[0][5], "123")
        self.assertNotIn("TRESUsageInTot", run.call_args.args[0][-1])

    def test_timeout_and_empty(self):
        with mock.patch.object(app, "run_command_result", side_effect=[
                ("", "command timed out", 124), ("", "", 0)]):
            with self.assertRaises(app.QueryError):
                app.read_jobs("RUNNING")
            self.assertEqual(app.read_jobs("RUNNING"), [])


class MonitorTests(unittest.TestCase):
    def test_no_overlap_and_delay_after_completion(self):
        import threading
        started = threading.Event()
        release = threading.Event()
        poll = app.Poll(30)

        def slow():
            started.set()
            release.wait(2)
            return 42

        calls = mock.Mock(side_effect=slow)
        with mock.patch.object(app.time, "monotonic", return_value=100) as clock:
            poll.start(calls)
            self.assertTrue(started.wait(1))
            clock.return_value = 150
            poll.start(calls)
            release.set()
            result = poll.results.get(timeout=2)
            poll.results.put(result)
            accepted = []
            self.assertTrue(poll.finish(accepted.append))
            self.assertEqual(accepted, [42])
            self.assertEqual(poll.due, 180)
            poll.start(calls)
        calls.assert_called_once()

    def test_cache_error_empty_and_reused_id(self):
        monitor = app.Monitor("running", 2, 30)
        monitor.set_jobs([job(), job("456", user="bob")])
        sample = job()
        sample.sampled = app.time.time()
        sample.mem_total_kib = 1024
        monitor.set_stats([sample])
        monitor.set_reservations({"123": 2048})
        monitor.sources["stats"].error = "timeout"
        row, = monitor.visible({"alice"}, {"cpu"})
        self.assertTrue(row.stale)
        self.assertEqual(row.mem_total_kib, 1024)
        self.assertEqual(row.mem_reserved_kib, 2048)
        monitor.sources["stats"].error = ""
        monitor.set_stats([job()])
        self.assertTrue(monitor.visible(None, None)[0].stale)
        monitor.set_jobs([app.replace(job(), started="later")])
        monitor.set_stats([sample])
        self.assertFalse(monitor.cache)
        self.assertFalse(monitor.reservations)

    def test_failed_queue_keeps_rows(self):
        monitor = app.Monitor("queued", 2, 30)
        monitor.set_jobs([job()])
        poll = monitor.sources["jobs"]
        poll.results.put((app.time.monotonic(), None, "timeout"))
        poll.finish(monitor.set_jobs)
        self.assertIn("stale", monitor.status())
        self.assertEqual(len(monitor.jobs), 1)
        poll.results.put((app.time.monotonic(), [], ""))
        poll.finish(monitor.set_jobs)
        self.assertFalse(monitor.jobs)

    def test_collector_round_trip_permissions_identity_and_expiry(self):
        import tempfile
        from pathlib import Path
        sample = job()
        sample.sampled = app.time.time()
        sample.mem_total_kib = 4096
        with tempfile.TemporaryDirectory() as directory:
            app.publish(directory, [sample], 30)
            path = Path(directory) / app.SNAPSHOT
            self.assertEqual(path.stat().st_mode & 0o777, 0o640)
            self.assertNotIn('"name"', path.read_text())
            monitor = app.Monitor("running", 2, 30, directory)
            with mock.patch.object(app, "read_job_statistics") as run:
                a, b = monitor.measure([job(), job(user="bob")])
                run.assert_not_called()
            self.assertEqual(a.mem_total_kib, 4096)
            self.assertIsNone(b.mem_total_kib)
            with mock.patch.object(app.time, "time", return_value=sample.sampled + 100):
                with self.assertRaises(app.QueryError):
                    app.read_snapshot(directory, [job()])
            path.chmod(0o666)
            with self.assertRaises(app.QueryError):
                app.read_snapshot(directory, [job()])
            Path(directory).chmod(0o777)
            with self.assertRaises(app.QueryError):
                app.publish(directory, [], 30)

    def test_mode_sources(self):
        for mode, keys in [("queued", {"jobs", "memres"}), ("nodes", {"nodes"})]:
            self.assertEqual(set(app.Monitor(mode, 2, 30).sources), keys)


class DisplayTests(unittest.TestCase):
    def test_scrolling_small_and_wide_displays(self):
        screen = mock.Mock()
        nodes = [app.Node(f"node{i}", "mixed", 1, 3, 0, 4, 1024, 512)
                 for i in range(40)]
        jobs = [job(str(i)) for i in range(40)]
        for size in [(2, 1), (12, 40), (24, 180)]:
            screen.getmaxyx.return_value = size
            for mode in ("dashboard", "nodes", "running", "queued"):
                n, j, nmax, jmax = app.draw_screen(
                    screen, mode, nodes, jobs, 100, 100, "jobs", None, None,
                    2, "slurm", False, "", None)
                if size[0] > 2:
                    if mode in ("dashboard", "nodes"):
                        self.assertEqual(n, nmax)
                    if mode != "nodes":
                        self.assertEqual(j, jmax)
            self.assertGreaterEqual(app.draw_detail(screen, jobs[0], "", 200), 0)

    def test_selection_and_end(self):
        screen = mock.Mock()
        screen.getmaxyx.return_value = (10, 90)
        with (mock.patch.object(app, "curses"), mock.patch.object(app, "Monitor") as monitor,
              mock.patch.object(app, "draw_detail", return_value=0) as draw):
            app.curses.KEY_END = 360
            app.curses.KEY_HOME = 262
            screen.getch.side_effect = [360, 10, 27, 262, 10, ord("q")]
            monitor.return_value.tick.return_value = False
            monitor.return_value.visible.return_value = [job(str(i)) for i in range(40)]
            app.curses_main(screen, 2, "running", color=False)
        self.assertEqual([call.args[1].jobid for call in draw.call_args_list], ["39", "0"])

    def test_color_boundaries(self):
        with mock.patch.dict(app.COLORS, {1: 1, 2: 2, 3: 3}):
            self.assertEqual([app.usage_color(p) for p in (None, 0, 69, 70, 90)],
                             [0, 1, 1, 2, 3])


class LoadTests(unittest.TestCase):
    def test_array_batch_with_fifty_foreign_jobs(self):
        jobs = [job(f"123_{i}", "alice" if i < 5 else "bob", str(1000+i))
                for i in range(55)]
        monitor = app.Monitor("running", 2, 30)
        monitor.set_jobs(jobs)
        with (mock.patch.object(app.os, "geteuid", return_value=1000),
              mock.patch.object(app.pwd, "getpwuid", return_value=mock.Mock(pw_name="alice")),
              mock.patch.object(app, "run_command_result", return_value=("", "", 0)) as run):
            monitor.measure(jobs)
        self.assertEqual(len(monitor.visible(None, None)), 55)
        run.assert_called_once()
        self.assertEqual(run.call_args.args[0][5], "1000,1001,1002,1003,1004")
