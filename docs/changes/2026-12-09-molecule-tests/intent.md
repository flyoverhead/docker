# Intent: molecule tests for every role, replacing Vagrant

## Problem

The collection has no integration tests in CI. `ci.yml` runs yamllint, ansible-lint and a collection build, but no role ever runs against a real system.

The only end-to-end harness is a local Vagrant box (`Vagrantfile`, `tests/`). It has these limits:
- It runs by hand on VMware Fusion.
- It uses one Debian 12 arm64 VM, which deploys all eleven roles at once.
- It covers no Ubuntu and no Debian 13.

So regressions in the `docker` role and the ten service roles reach real hosts before anything executes them. The server collection now has a molecule harness in CI (flyoverhead/server PRs #21–#23), and Vagrant was removed there. This repository should follow the same pattern.

## Outcome

- Every role has a molecule scenario that runs converge, an idempotence pass and verify asserts against Debian 12, Debian 13 and Ubuntu 24.04. The roles are `docker`, `alertmanager`, `caddy`, `dnscrypt`, `grafana`, `node_exporter`, `pihole`, `prometheus`, `singbox`, `torrserver` and `xray`.
  - Service roles run their containers on a real Docker engine, installed by the `docker` role inside the test system.
  - Verify checks that the service answers, not only that the container exists.
- GitHub Actions runs the scenarios on free GitHub-hosted runners.
  - On a pull request, it runs only the scenarios whose role, a role they depend on, or the shared harness changed.
  - On push to `main`, weekly and on manual dispatch, it runs all of them.
- A second converge that reports `changed` fails the job.
- After the scenarios pass, the README and each role's `meta/main.yml` list the platforms that are actually tested. Ubuntu 24.04 is added if it passes.
- The Vagrant harness is gone: `Vagrantfile`, `tests/`, Taskfile `deploy`/`destroy`, the README section, and the `.gitignore` and `galaxy.yml` entries.
- `task molecule -- <scenario> [distro] [command]` runs a scenario locally on macOS with only Docker.

## Affected

- Repository `flyoverhead/docker`:
  - new `extensions/molecule/`;
  - `.github/workflows/ci.yml` and a scenario-selection script;
  - Taskfile, README, CHANGELOG and `galaxy.yml`;
  - each role's `meta/main.yml`.
- Contributors: the local test command changes from `task deploy` to `task molecule`.
- Role behaviour and variables don't change. A real bug a test exposes is fixed in this change only if it's small; otherwise it's recorded and split out.

## Constraints

- Free plans and open-source tools only: a public repo on GitHub-hosted runners, molecule, ansible-core, community.docker and official base images.
- The harness reuses the server pilot's design wherever it fits:
  - systemd containers built from the official images;
  - SSH connection;
  - static IPs;
  - a controller container for macOS;
  - `Acquire::By-Hash "force"`;
  - Ubuntu `-security` from `security.ubuntu.com`;
  - the binfmt/cgroupns lessons.
- It must not run against real hosts.
- The existing `lint` job and its pins stay as they are.
- Image tags come from role defaults, so CI tests what users get.

## Open questions

- How does Docker run inside the privileged systemd test container: storage driver, `/var/lib/docker` on a volume, cgroup setup? Settled in `spec.md`.
- Docker Hub's anonymous pull limit on shared runner IPs, given 11 roles × 3 distros of image pulls. Do we need a pull-through cache, fewer pulls, or a smaller matrix for service roles (for example all distros for `docker`, one distro for each service role)?
- The VPN and DNS roles (`singbox`, `xray`, `dnscrypt`, `pihole`) need ports 53, 443 and host networking, and some need secrets (UUIDs, keys, Telegram). Which test values do we use, and what can verify prove without real clients?
- Does the harness get copied into each repo, or shared (a common repository or a published collection)? Copying keeps each repo standalone. Sharing avoids drift across six repos.

## Links

- Server pilot: flyoverhead/server `docs/changes/2026-12-09-molecule-tests/` and PRs #21–#23.
