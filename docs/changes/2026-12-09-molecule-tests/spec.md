# Spec: molecule tests for every role, replacing Vagrant

Intent: `intent.md` in this folder.

## Approach

**Copy the server pilot's harness** (`flyoverhead/server` `extensions/molecule/` at `2acf230`) into this repository and adapt it. Decided at the intent gate: each repository stays standalone.

Kept as in server:
- An Ansible-native molecule setup with no driver plugin.
- The shared `config.yml`, plus `create.yml` and `destroy.yml` written with community.docker.
- A privileged systemd test image built from the official `debian:bookworm`, `debian:trixie` and `ubuntu:noble` images:
  - `cgroupns: private`;
  - `systemd-binfmt` masked;
  - `polkitd` and `dbus` baked in;
  - `Acquire::By-Hash "force"`;
  - an entrypoint that unmounts Docker's bind mounts of `/etc/hostname`, `/etc/hosts` and `/etc/resolv.conf`.
- Static IPs on a `molecule` Docker network.
- The Ubuntu inventory takes `-security` from `security.ubuntu.com`.
- `task molecule` runs through a controller container.
- Scenario selection reads role dependencies from each `prepare.yml`.
- The CI `changes` and `molecule` jobs, with actions pinned by SHA.

Differences from server:

1. **No sshd bootstrap.** This collection doesn't manage sshd, so the test image gets the connection set up directly:
   - `create.yml` uses `docker_container_exec` to make a `molecule` user with passwordless sudo and the generated key.
   - Ansible connects as that user on port 22 with `become`, as on a production host.
   - `docker_users` defaults to `ansible_user`, so the docker group membership is tested for a real non-root user.
2. **Docker inside the test container.**
   - `/var/lib/docker` and `/var/lib/containerd` are anonymous volumes. Inner overlay2 can't sit on the container's own overlayfs root, but it works on the volume's host filesystem.
   - The `docker` role installs Docker CE from `download.docker.com`, as in production.
   - Service containers run inside the test container. `network_mode: host` therefore means the test container's network namespace, so the ports never touch the runner or the Mac.
3. **Matrix (decided at the intent gate).**
   - `docker` runs on debian12, debian13 and ubuntu2404.
   - Each service role runs on debian13 only, because the distro matters for the engine install, not for what runs in the containers.
   - That gives 3 + 10 = 13 jobs.
   - `molecule-scenarios.sh` outputs a matrix `include` list of `{scenario, distro}` pairs instead of a list of scenarios. The rule lives in the script: `docker` gets every inventory host, the rest get `debian13`.
4. **Prepare.** Each service scenario's `prepare.yml` runs `flyoverhead.docker.docker`. `prometheus` also runs `node_exporter` and `alertmanager`: its default scrape jobs read their variables, and its verify checks that those targets are up.

Rejected:
- **Docker socket passthrough** (the test container uses the runner's engine): it doesn't test the `docker` role's install, and service containers would land on the runner.
- **The `vfs` storage driver**: slow and disk-hungry with images this size.
- **A shared harness repository**: decided against at the intent gate.
- **The full 33-job matrix**: it multiplies Docker Hub pulls for no extra coverage.

## Interfaces

Role variables and defaults don't change. New in the repository:

| Path | Purpose |
|---|---|
| `extensions/molecule/config.yml`, `requirements.{txt,yml}` | Shared molecule config and pins, the same versions as server |
| `extensions/molecule/inventory/` | `hosts.yml` (debian12 .212, debian13 .213, ubuntu2404 .224), `group_vars/molecule.yml` (connection and test values), `host_vars/ubuntu2404/main.yml` (only if a role needs Ubuntu apt sources; the `docker` role uses its own repository) |
| `extensions/molecule/utils/{image,controller,playbooks}/` | Test image with the Docker volumes, controller, and create/destroy |
| `extensions/molecule/<role>/` | One scenario per role: `molecule.yml`, `converge.yml`, `verify.yml`, and `prepare.yml` for service roles |
| `.github/scripts/molecule-scenarios.sh` | Outputs a matrix `include` JSON |
| `.github/workflows/ci.yml` | `schedule` and `workflow_dispatch` triggers, per-event concurrency, plus the `changes` and `molecule` jobs |
| `Taskfile.yml` | `molecule` replaces `deploy`, `destroy`, `provision`, `reload` and `play` |

Test values in `group_vars/molecule.yml`:
- Telegram token and chat id are empty, as in the Vagrant group_vars.
- `singbox_clients_config` and `xray_clients_config` are copied whole, with `path` pointed at a controller temp directory. Otherwise the roles' `delegate_to: localhost` writes client configs into `extensions/molecule/inventory/files/`.
- The grafana and pihole web passwords stay at the role defaults (`grafana` and `pihole`).

## Behaviour

Sequence: destroy, create, prepare, converge, idempotence, verify, destroy. Idempotence fails on any `changed`.

Verify checks behaviour, not only that a container exists:

| Scenario | Verify |
|---|---|
| `docker` | `docker.service` active. `docker info` reports the `overlay2` driver and the `json-file` log driver with the role's `log-opts`. `molecule` is in the `docker` group. The compose plugin answers `docker compose version`. |
| `node_exporter` | `GET :9100/metrics` contains `node_exporter_build_info` with the default tag's version |
| `alertmanager` | `GET :9093/-/ready` returns 200, and the config has the telegram receiver |
| `prometheus` | `GET :9090/-/ready` returns 200. `/api/v1/targets` shows `node-exporter`, `alertmanager` and `prometheus` as `up` (retried until scraped). |
| `grafana` | `GET :3000/api/health` reports database `ok`. A datasource named `prometheus` exists (API with the test admin credentials). |
| `dnscrypt` | A DNS query to `127.0.0.1:5353` resolves a public name (retried; needs internet) |
| `pihole` | A DNS query to `127.0.0.1:53` for `pi.hole` answers locally, with no upstream needed. `GET :8080/admin/` returns 200. The configured lists are in the gravity database. |
| `singbox` | The container is running and `:443` is listening. `sing-box check` passes on the rendered config. Client configs are generated on the controller. |
| `xray` | The container is running and `:443` is listening. `xray run -test` passes on the rendered config. Client configs are generated on the controller. |
| `torrserver` | `GET :8070/echo` returns the version |
| `caddy` | `:80` answers and `127.0.0.1:8443` is listening, with test values `domain: molecule.test` and the site served |

DNS queries go through `docker exec` into the service container or through `python3`, so the test image needs no `dnsutils`.

Failure modes:
- A Docker Hub rate-limit or a 404 from a mirror fails a job. A rerun fixes it.
- dnscrypt depends on public resolvers.

Check mode is not run, as in server.

## Rollback

Revert the PR. The harness lives in `extensions/` and `.github/`, both excluded from the built collection, so released collections don't change. The Vagrant harness comes back with the revert.

## Testing

- Locally on arm64, every scenario passes on its distros through `task molecule`, with 0 changed on idempotence.
- CI on x86_64: all 13 jobs pass before the README and `meta` platforms change. Ubuntu 24.04 is added to `docker` meta and the README only after its job passes. Service roles list the same platforms as `docker`, because their engine comes from it.
- Lint matches CI: `ansible-lint -c .config/ansible-lint.yml` and yamllint with `.config/yamllint.yml`. The harness collections are installed in the lint job, as in server.
- The built collection contains nothing from `extensions/`, `.github/` or `docs/`.
- Real bugs the scenarios expose are fixed here only if they're small, and recorded in `plan.md`.

## Out of scope

- Real VPN client traffic through `singbox` or `xray`, and public reachability of caddy over TLS.
- Telegram notifications from alertmanager.
- Check mode runs.
- arm64 in CI. It stays local, as in server.
- Other repositories. They follow in their own PRs.
