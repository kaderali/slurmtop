import importlib.machinery
import importlib.util
import pathlib
import unittest
from unittest import mock


SCRIPT = pathlib.Path(__file__).parents[1] / "slurmtop"
loader = importlib.machinery.SourceFileLoader("slurmtop", str(SCRIPT))
spec = importlib.util.spec_from_loader(loader.name, loader)
slurmtop = importlib.util.module_from_spec(spec)
loader.exec_module(slurmtop)


def job(jobid="123", user="alice", stats_jobid=None, cpus=4):
    return slurmtop.Job(
        jobid=jobid,
        user=user,
        partition="cpu",
        name="name",
        state="RUNNING",
        elapsed="00:10",
        nodes=1,
        cpus=cpus,
        reason_or_nodelist="node1",
        stats_jobid=stats_jobid,
    )


class JobReadingTests(unittest.TestCase):
    def test_array_job_keeps_display_and_concrete_statistics_ids(self):
        queue_output = slurmtop.SEPARATOR.join(
            "21116_850 21976 alice cpu PENDING 0:00 1 4 N/A Priority work".split()
        )

        with mock.patch.object(slurmtop, "run_command", return_value=queue_output):
            jobs = slurmtop.read_jobs("PENDING")

        self.assertEqual(jobs[0].jobid, "21116_850")
        self.assertEqual(jobs[0].stats_jobid, "21976")


class MemoryStatisticsTests(unittest.TestCase):
    def test_other_users_jobs_do_not_trigger_sstat(self):
        with (
            mock.patch.object(slurmtop.os, "geteuid", return_value=1000),
            mock.patch.object(
                slurmtop.pwd, "getpwuid", return_value=mock.Mock(pw_name="alice")
            ),
            mock.patch.object(slurmtop, "run_command_result") as run,
        ):
            slurmtop.read_job_statistics([job(user="bob")])

        run.assert_not_called()

    def test_only_own_jobs_are_queried(self):
        jobs = [job("123", "alice"), job("456", "bob")]
        with (
            mock.patch.object(slurmtop.os, "geteuid", return_value=1000),
            mock.patch.object(
                slurmtop.pwd, "getpwuid", return_value=mock.Mock(pw_name="alice")
            ),
            mock.patch.object(
                slurmtop, "run_command_result", return_value=("", "", 0)
            ) as run,
        ):
            slurmtop.read_job_statistics(jobs)

        self.assertEqual(run.call_count, 1)
        self.assertEqual(run.call_args.args[0][5], "123")

    def test_successful_empty_result_is_not_retried(self):
        with (
            mock.patch.object(slurmtop.os, "geteuid", return_value=0),
            mock.patch.object(
                slurmtop, "run_command_result", return_value=("", "", 0)
            ) as run,
        ):
            slurmtop.read_job_statistics([job()])

        self.assertEqual(run.call_count, 1)

    def test_invalid_tres_field_uses_legacy_query_once(self):
        results = [
            ("", 'Invalid field requested: "TRESUsageInTot"', 1),
            ("", "", 0),
        ]
        with (
            mock.patch.object(slurmtop.os, "geteuid", return_value=0),
            mock.patch.object(slurmtop, "run_command_result", side_effect=results) as run,
        ):
            slurmtop.read_job_statistics([job()])

        self.assertEqual(run.call_count, 2)
        self.assertNotIn("TRESUsageInTot", run.call_args_list[1].args[0][-1])

    def test_concrete_array_id_is_queried_and_mapped(self):
        current = job("21116_850", stats_jobid="21976")
        output = "21976.0|00:00:08|10M|12M|2|mem=25M|\n"
        with (
            mock.patch.object(slurmtop.os, "geteuid", return_value=0),
            mock.patch.object(
                slurmtop, "run_command_result", return_value=(output, "", 0)
            ) as run,
        ):
            slurmtop.read_job_statistics([current])

        self.assertEqual(run.call_args.args[0][5], "21976")
        self.assertEqual(current.mem_total_kib, 25 * 1024)


if __name__ == "__main__":
    unittest.main()
