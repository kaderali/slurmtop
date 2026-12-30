# Architecture and decision record

## Runtime and data flow

[slurmtop](slurmtop) is a single executable Python 3 script. Standard-library
`argparse`, `curses`, `subprocess`, `threading`, `queue` and `json` keep
installation simple. `main()` checks only the Slurm clients needed by the mode.
[install.sh](install.sh) copies the executable to `/usr/local/bin/slurmtop`
as root with mode 0755. It does not configure Slurm or provision a service.

| Source | Interface | Default cadence |
|---|---|---|
| Nodes | `read_nodes` uses `sinfo -N` with `%N,%T,%C,%m,%e` separated by pipes | 2 s |
| Jobs | `read_jobs` uses `squeue` by state with ASCII unit separators and job name last to allow pipes | 2 s |
| Reservations | `read_reservations` uses a state-wide `squeue --Format=JobID:128,tres-alloc:512` to avoid long ID lists | 30 s while jobs exist |
| Running job metrics | `Monitor.measure` reads local `sstat` output or a shared snapshot | 30 s |

`curses_main` calls `Monitor.tick`. Each source has a `Poll` that runs one
background call at a time and queues its result. Scheduling from completion
using monotonic time avoids immediate retries after slow calls. Slurm processes
have a 10 s timeout. `stop_commands` terminates outstanding clients on exit.
Only the UI thread merges results and draws the interactive views.

`Node` stores state, CPU counts and memory in MiB. `Job` holds queue fields
and optional measurements, with memory normalized to KiB. `Job.key` combines
allocation ID (display ID fallback), display ID, owner and start time.
This keeps cached statistics and selection tied to an allocation. Successful
queue reads prune departed keys. Failed reads keep previous data. A successful
empty queue clears it. Missing measurements are distinct from zero.

## Slurm compatibility and load

- Keep `squeue %i` for display and `%A` for the concrete allocation. Never
  send array expressions to `sstat`. Filter by effective user unless root,
  deduplicate numeric IDs and batch up to 5,000 per invocation.
- The target rejected `JobIDRaw`. Use `sstat -a -n -P` with `JobID`.
  Only an explicit invalid-field error for `TRESUsageInTot` triggers the
  legacy retry. Remember that capability for the session. Empty success
  never warrants another command. One process may generate many RPCs.
- These decisions address a historical report of over 1,800 failed statistics
  queries for 55 running jobs and refreshes around ten seconds.
- `apply_statistics` aggregates active steps. Prefer TRES memory, fall back
  per step to `AveRSS × NTasks`, and take the largest task MaxRSS. Keep
  reservations separate. `update_cpu` compares compatible samples and
  otherwise retains the elapsed-time estimate. See [README.md](README.md)
  for units, GPU totals and interpretation.

## Optional sharing

`collect` runs in the foreground, independently of curses. A single writer
atomically replaces `slurmtop.json` (0640) in a trusted directory. Version 1
contains creation time, interval and job records with identity, sample time,
CPU calculation mode and metrics. Clients match their own queue by key and
check file ownership, permissions, version and age. No local statistics fallback
avoids extra RPCs. File access exposes every record regardless of UI filters.
See the [collector instructions](README.md#optional-shared-collector) before use.

## Site context reported by the user

Development checkout on `vmlars` at `/projects/slurmtop`. Production uses
Debian, controller/login host `zeus` and compute nodes such as `node001`.
Reported settings below are compatibility context, not deployment instructions.

```text
AccountingStorageType=accounting_storage/slurmdbd
JobAcctGatherType=jobacct_gather/linux
JobAcctGatherFrequency=30
ProctrackType=proctrack/cgroup
SelectType=select/cons_tres
SelectTypeParameters=CR_CORE_MEMORY
TaskPlugin=task/cgroup,task/affinity
```

The 30 s statistics default follows the reported accounting frequency.
Current live settings and exact Slurm version remain unverified.
