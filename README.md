# slurmtop

An interactive Slurm monitor for Linux terminals. The dashboard shows node
capacity and running jobs. Use the queue view to inspect pending jobs.

## Getting started

Run the executable directly from the checkout. It uses Python 3 with
`curses` and the standard library only. Use Python 3.10 or later for the tests.
The Slurm clients must already be configured for the cluster.

```sh
./slurmtop
./slurmtop -n
./slurmtop -q
./slurmtop -r -i 5 --stats-interval 30
```

For an optional system-wide installation, review and run `sudo ./install.sh`.
It copies the single executable to `/usr/local/bin/slurmtop`. It does not
install Slurm or start a collector.

| Option | Effect |
|---|---|
| `-n`, `--nodes` | Nodes only, requires `sinfo` |
| `-q`, `--queued` | Pending jobs only, requires `squeue` |
| `-r`, `--running` | Running jobs, requires `squeue` and normally `sstat` |
| `-i`, `--interval SEC` | Node and job list interval, default 2 seconds |
| `--stats-interval SEC` | Live statistics, snapshot read or collector interval, default 30 seconds |
| `--no-color` | Disable colors, also supported via `NO_COLOR` |
| `--snapshot DIR` | Read statistics from a collector instead of invoking `sstat` |
| `--collect DIR` | Publish statistics in the foreground without curses |
| `--once` | Publish one collector snapshot and exit |
| `-h`, `--help` | Show available options |

The dashboard needs the clients for both nodes and running jobs.
Intervals accept fractional seconds between 0.2 and 86400. Choose a statistics
interval close to the site's accounting frequency. Very short intervals can
increase controller and compute node load and produce uneven CPU readings.

## Keyboard controls

| Key | Action |
|---|---|
| Tab | Switch dashboard focus between nodes and jobs |
| Up / Down | Scroll nodes, select a job or scroll job details |
| Page Up / Page Down, Home / End | Move by a page or jump to the beginning or end |
| Enter | Open the selected job or return to the list |
| Esc | Return from details |
| u / p | Filter by user or partition. Enter comma-separated values or an empty line to clear |
| c / m | Sort by CPU or memory usage. Pending jobs use requested CPUs or memory |
| t / j | Sort by elapsed time or natural job ID order |
| s | Restore Slurm order |
| r | Request an immediate refresh of idle sources |
| q | Quit from any view outside a filter prompt |

Repeat a sort key to reverse direction. Missing measurements stay last.
Job selection follows the allocation across automatic refreshes. The detail
view wraps long values and closes if the job leaves the list.

## Reading the display

Each node shows CPU symbols and counts in allocated/idle/other/total order.
`#` means allocated, `.` idle, `!` other, `X` down or failed, `D` draining
or drained, and `M` maintenance. Draining nodes retain their allocated CPUs.
The free/total memory pair compares OS-reported free memory with configured
node memory ([sinfo](https://slurm.schedmd.com/sinfo.html), fields `%e` and
`%m`). These values can differ from memory available to the scheduler.

| Column | Meaning |
|---|---|
| JOBID | Display ID from [squeue](https://slurm.schedmd.com/squeue.html) `%i`. Details also show the concrete allocation ID from `%A` |
| N / CPU | Node and CPU counts |
| CPU% | Change in summed active-step CPU seconds divided by wall time and allocated CPUs, multiplied by 100 |
| MEM | Sum of active-step `mem` from `TRESUsageInTot`, falling back per step to `AveRSS × NTasks` |
| MEM/CPU | MEM divided by allocated CPUs |
| MAXRSS | Largest single-task MaxRSS across the reported steps |
| MEMRES | Job memory allocation or request from `tres-alloc` |
| GPU% / GPUMEM | Sum of Slurm `gres/gpuutil` and `gres/gpumem` across reported steps |

The first CPU sample uses summed `AveCPU × NTasks` divided by elapsed time
and allocated CPUs. A counter reset or a change in steps, task counts or CPU
allocation also uses this estimate. Details identify the interval or average
calculation. Completed steps may be absent. Accounting updates are discrete,
so an interval value may exceed 100%.

GPU columns appear when Slurm reports GPU accounting data. GPU% can exceed
100 across tasks. The figures can represent high-water marks and depend on
the site's [GPU accounting support](https://slurm.schedmd.com/gres.html#Accounting).
No GPU utilities or extra node queries are used. Memory units K, M, G, T and P
are binary. A dash means unavailable. Green indicates less than 70% utilization,
yellow starts at 70% and red at 90%. Colors apply to allocated CPU share on
nodes, job CPU% and MEM relative to MEMRES. Unavailable nodes are highlighted.

## Refresh and failure handling

Independent background queries keep curses responsive. Only the main thread
updates the display and caches. Each source schedules its next poll after
completion and allows one outstanding refresh. A command times out after ten
seconds. Reservations use a separate state-wide `squeue` query every 30 seconds
while jobs are present. New jobs can wait until the next sample for measurements.

Normal users request only their own live statistics. Root can query all
visible jobs. Filters narrow live requests. Numeric allocation IDs are
deduplicated and sent to `sstat -a` in batches of up to 5,000. A single
command can cause multiple Slurm RPCs. The parser uses `JobID`. An unsupported
`TRESUsageInTot` triggers one legacy retry and is remembered for the session.
An empty successful response never triggers a retry.

The status line reports time since each successful poll or an error. Cached
data survives command failures. A leading `~` flags a row with stale measurements.
Details show the age of the actual statistics sample. A successful empty queue
clears the jobs and their caches. Results for departed allocations are ignored.

## Optional shared collector

A collector can reduce repeated live queries by multiple monitors. Use it
only if site policy permits sharing resource measurements. A reader with
file access can inspect **all** published records, including owner, job IDs,
start time and metrics, even if the UI filters them. Job names and command
lines are omitted. No listener or client-supplied commands are involved.

Use a dedicated, trusted directory owned by the writer, with no group or
other write access. For a root collector, an administrator can provision
a root-owned setgid directory with mode `2750` and a dedicated reader group.
Use trusted parent directories and a trusted Slurm client PATH. Run a single
writer per directory. The following examples assume the directory already
exists and the writer has the intended privileges.

```sh
slurmtop --collect /run/slurmtop --once
slurmtop --collect /run/slurmtop --stats-interval 30
slurmtop --snapshot /run/slurmtop
```

The foreground writer atomically replaces `slurmtop.json` with mode `0640`.
A non-root writer only gathers its own jobs. A client accepts files owned by
root or its own effective user, rejects group/other writable files, and checks
format and age. Keep clocks and Slurm start-time formatting consistent.
Files expire after twice the writer interval plus ten seconds. Clients keep
previous measurements marked stale on errors and never fall back to local
`sstat`. The client still queries its own job list and reservations.
Stopping the writer leaves the last file on disk.

## Tests

```sh
python3 -B -m unittest discover -s tests -v
```

Tests use simulated Slurm data and temporary fake commands. Terminal integration
tests use a Linux pseudo-terminal with the xterm-256color terminfo entry.
They require no cluster, network access or elevated privileges.
