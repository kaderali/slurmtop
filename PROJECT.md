# slurmtop project brief

slurmtop is a read-only, htop-style terminal monitor for Slurm clusters.
Users need to see where CPUs are allocated, which jobs run or wait, and
how measured resource use compares with reservations. The main target is
a Debian login host with configured Slurm clients.

## Requirements

- Start with a combined node and running-job dashboard. Offer independent
  node, running and queued views. Support scrolling, keyboard selection,
  job details, sorting, user and partition filters, and manual refresh.
- Show node state, CPU occupancy and free/configured memory. Keep allocated
  CPUs visible during drain. Use colors where available and remain usable
  without them.
- Distinguish job CPU use, measured memory, per-CPU memory, peak task RSS
  and requested or allocated memory. Show GPU accounting when available.
  Sort pending jobs by requested resources. Preserve array display IDs.
- Keep other users' visible jobs listed even when live metrics are unavailable.
  Respect Slurm permissions. Shared statistics are an optional site decision.
- Stay responsive when nodes stall. Minimize RPCs, separate cluster and
  statistics intervals, retain valid data during failures and identify
  stale or missing values. Avoid unnecessary Python dependencies.

## Boundaries and references

Monitoring does not submit, cancel or modify jobs or administer Slurm.
The optional collector shares measurements via a file. Standard operation
requires no privileged service. Simulated tests are the development baseline.

See [README.md](README.md) for controls, options, metric definitions and
installation, [ARCHITECTURE.md](ARCHITECTURE.md) for implementation choices,
[STATUS.md](STATUS.md) for evidence and pending work, and
[AGENTS.md](AGENTS.md) for contributor instructions.
