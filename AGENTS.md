# Working on slurmtop

## Start every session here

1. Read [PROJECT.md](PROJECT.md), [ARCHITECTURE.md](ARCHITECTURE.md) and
   [STATUS.md](STATUS.md) before planning or editing. Apply the documented
   requirements, preferences and decisions. Use [README.md](README.md) for user workflows.
2. Check `git status --short --branch`, staged and unstaged diffs, and recent
   commits. Preserve existing work and staging. Verify dated claims against
   the current checkout. Flag conflicts and unknowns instead of guessing.
3. Communicate with the user in German. Write source, comments, tests, UI,
   README and project memory in English.

## Development and verification

- Preserve existing features and the standalone standard-library executable.
  Keep curses on the main thread. Protect the Slurm query and permission
  rules in [ARCHITECTURE.md](ARCHITECTURE.md).
- Cover behavior changes with automated tests using simulated Slurm output.
  Run `python3 -B -m unittest discover -s tests -v` from the repository root.
  For UI or process changes exercise the pseudo-terminal tests. For query
  changes check both returned values and command counts, including arrays,
  foreign jobs, empty results and failures.
- Update the README for functional changes. Check relevant diffs and run
  `git diff --check` plus `git diff --cached --check`. Report what was
  actually tested and distinguish simulations from cluster measurements.

## Git, releases and production

- Never commit or push without an explicit user request for that action.
  Keep changes scoped. Before an authorized push inspect the branch, upstream
  and `git remote get-url --push --all origin`. On the development checkout
  `origin` fetches from Styx and pushes to **both Styx and GitHub**.
  The separate `github` remote targets GitHub. Verify each clone independently.
- Never change production Slurm configuration. Do not install, deploy or
  start a production collector without explicit user instruction. Keep routine
  tests local. Coordinate live validation separately with the user.
- Do not infer release, tag or deployment approval from permission to edit,
  commit or push. No automatic release workflow is documented.

## Maintain the memory

- Keep these four root files together in Git. Include relevant updates in
  the next authorized commit and distribution. Check that new memory files
  are tracked. Never store credentials, passwords, keys, tokens or secrets.
- Update the appropriate files proactively when requirements, decisions,
  implementation or workflows change. After each substantial task update
  STATUS.md with the date, result, checks, remaining limitations and next steps.
- Record the reason when superseding a decision. Label plans and unverified
  assumptions explicitly. Keep entries compact, link to authoritative details,
  and remove outdated duplication. Reconcile all four files with the code,
  tests and README before finishing.
