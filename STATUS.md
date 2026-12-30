# Development status

Last updated 2026-12-30. Application baseline reviewed at `0e51298` on `main`.

## Implemented and checked

- `b5ace9d` preserved CPU allocations during drain. `a4c534e` addressed array
  IDs and unauthorized statistics queries. `0e51298` includes the asynchronous
  monitor, independent intervals, caches, CPU deltas, node memory, conditional
  GPU metrics, colors, job details, queue sorting and optional file collector.
  See [README.md](README.md) for user-visible behavior.
- Established the four-file project memory with [AGENTS.md](AGENTS.md) as
  entry point. No application or production changes in this documentation task.
- All 29 tests passed locally on Python 3.14.4. The suite uses simulated
  commands and Linux pseudo-terminals. CLI help and shell syntax also checked.
  [test_slurmtop.py](tests/test_slurmtop.py) covers permissions and arrays,
  [test_monitor.py](tests/test_monitor.py) covers metrics, caching, scheduling
  and display, and [test_terminal.py](tests/test_terminal.py) exercises curses,
  blocked process shutdown, filtering and the collector client.
- Local tracking refs at review time were `origin/main` at `0e51298` and
  `github/main` at `a4c534e`. Actual server heads were not queried. No local
  release tags or repository CI configuration were found.

## Limitations and technical debt

- Current production executable and Slurm version are unknown. An earlier
  investigation found an older copy on zeus. Check the actual executable
  before attributing missing metrics to cluster configuration.
- No production performance measurements for this revision. The simulated
  55-job case requests five own allocations in one command. This does not
  measure internal RPCs. CPU deltas reflect discrete accounting samples.
  GPU availability and interpretation on the target remain unverified.
- Code review risks, not confirmed production incidents: a malformed node or
  job row can fail an entire poll during field unpacking. Reservation results
  are matched by ID alone before caching, so a late result could be assigned
  to a reused ID. Add targeted simulations before changing behavior.

## Next steps and open decisions

No further implementation is known to be in progress. Proposed priorities:

1. Coordinate a read-only smoke test on zeus. Check executable path and
   revision, Slurm fields, array mapping, permissions, memory and CPU over
   multiple accounting cycles, responsiveness and actual query load.
2. Add regression cases for the parsing and reservation risks above.
3. Before any shared collector rollout, decide whether sharing is allowed,
   who may read all records, and who manages the writer and trusted directory.
   No collector deployment is confirmed.
4. Confirm remote synchronization before an authorized release. A versioning
   and release policy has not been specified. Follow [AGENTS.md](AGENTS.md).
