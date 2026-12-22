# `flyoverhead.docker`

[![Version](https://img.shields.io/badge/version-2.9.1-blue)](galaxy.yml)
[![ansible-core](https://img.shields.io/badge/ansible--core-%E2%89%A52.16-black?logo=ansible&logoColor=white)](https://docs.ansible.com/ansible-core/devel/index.html)
[![License](https://img.shields.io/badge/license-GPL--3.0--only-green)](https://www.gnu.org/licenses/gpl-3.0)
[![Platform](https://img.shields.io/badge/platform-Debian%2012%20%7C%2013%20%7C%20Ubuntu%2024.04-A81D33?logo=debian&logoColor=white)](#-supported-os)
[![Roles](https://img.shields.io/badge/roles-11-orange)](#-roles)

Docker services deployment and configuration.

## 🚀 Quick Start

### Requirements

- `ansible-core >=2.16`

- Collections: `ansible.posix >=1.5.4`, `community.docker >=3.8.0`,
  `community.general >=8.0.0`

- `jmespath` on the controller (the VPN roles use the `json_query` filter)

- Task `>=3.20` and Docker for the molecule tests

The `docker` role installs `python3-requests` on every managed host, which the
`community.docker` modules need there.

### Installation

Installing the collection dependencies:

```bash
ansible-galaxy collection install -r requirements.yml
pip install -r requirements.txt
```

Installing the collection itself:

```bash
ansible-galaxy collection install git+https://github.com/flyoverhead/docker.git
```

### Roles usage

Full documentation and usage examples of role `<role>` can be found in
`roles/<role>/README.md`.

Run `flyoverhead.docker.docker` first, on every host. Every other role reads
`docker_path`, `docker_network_mode`, `docker_restart_policy` and
`docker_timezone` from its defaults, and needs the engine and
`python3-requests` in place.

### Example Playbook

```yaml
---
- hosts: all
  become: true
  gather_facts: true
  roles:
    - flyoverhead.docker.docker
    - flyoverhead.docker.node_exporter
    - flyoverhead.docker.prometheus
    - flyoverhead.docker.alertmanager
    - flyoverhead.docker.grafana
    - flyoverhead.docker.dnscrypt
    - flyoverhead.docker.pihole
    - flyoverhead.docker.torrserver
    - flyoverhead.docker.xray
```

## 🖥 Supported OS

| OS | Status |
| :--- | :--- |
| Debian 12 "Bookworm" (AArch64, x86_64) | Tested (molecule): `docker` |
| Debian 13 "Trixie" (AArch64, x86_64) | Tested (molecule): every role |
| Ubuntu 24.04 "Noble" (AArch64, x86_64) | Tested (molecule): `docker` |

The service roles only need the engine, so their scenarios run on Debian 13
alone. x86_64 runs in CI; AArch64 was run locally.

Debian 11 "Bullseye" is no longer listed: nothing in the collection is
bullseye-specific, but it is out of standard support and is not tested.

## 📦 Roles

<details>
<summary><b>All 11 roles</b> — image and pinned tag for each</summary>

| Name | Description | Image | Version |
| :--- | :--- | :--- | :--- |
| [alertmanager](roles/alertmanager/README.md) | `Alertmanager` alert routing and notification | `prom/alertmanager` | `v0.35.0` |
| [caddy](roles/caddy/README.md) | `Caddy` static site with automatic Let's Encrypt TLS, e.g. a self-hosted REALITY target | `caddy` | `2.11.9` |
| [dnscrypt](roles/dnscrypt/README.md) | `DNSCrypt Proxy` encrypted upstream resolver | `klutchell/dnscrypt-proxy` | `2.1.20` |
| [docker](roles/docker/README.md) | `Docker` engine, shared paths and daemon settings | n/a (apt) | repository latest |
| [grafana](roles/grafana/README.md) | `Grafana` dashboards and provisioning | `grafana/grafana` | `13.3.1` |
| [node_exporter](roles/node_exporter/README.md) | `Node exporter` host metrics | `prom/node-exporter` | `v1.12.1` |
| [pihole](roles/pihole/README.md) | `Pi-hole` DNS ad blocking | `pihole/pihole` | `2026.11.0` |
| [prometheus](roles/prometheus/README.md) | `Prometheus` metrics collection and alerting rules | `prom/prometheus` | `v3.16.0` |
| [singbox](roles/singbox/README.md) | `Sing-box` VLESS + REALITY VPN | `ghcr.io/sagernet/sing-box` | `v1.13.21` |
| [torrserver](roles/torrserver/README.md) | `TorrServer` torrent streaming | `ghcr.io/yourok/torrserver` | `MatriX.150` |
| [xray](roles/xray/README.md) | `Xray` VLESS + REALITY VPN | `teddysun/xray` | `26.11.9` |

</details>

Every image tag is pinned in the role's `defaults/main.yml`. Nothing tracks a
moving tag: the update detection in each role compares the running container's
image against the pinned tag, which a moving tag would defeat.

## 🏗 Role Structure

<details>
<summary><b>The files a service role is made of</b> — and why an image change recreates rather than restarts</summary>

Every service role follows the same shape:

| File | Purpose |
| :--- | :--- |
| `tasks/detect.yml` | Sets `<role>_container_exists` and `<role>_container_update` |
| `tasks/install.yml` | Runs when the container does not exist |
| `tasks/update.yml` | Runs when the pinned tag differs from the running image |
| `tasks/config.yml` | Always runs; renders configuration and data volumes. `node_exporter` and `torrserver` have none |
| `handlers/main.yml` | `start` / `restart` / `recreate container` |

`restart container` maps to `docker compose restart`, which reloads
bind-mounted configuration. An image change goes through `recreate container`
(`docker compose up` with `pull: always`, `recreate: always`), because
`restart` would keep running the old image.

</details>

## 🏷 Tags

Every role exposes `<role>.detect`, `<role>.install`, `<role>.update` and,
where it has one, `<role>.config`. The VPN roles use a different split —
`<role>.docker`, `<role>.server`, `<role>.clients`, `<role>.tuning` — described
in their own READMEs.

```bash
# render every configuration file without touching images
ansible-playbook -i inventory.yml playbook.yml --tags prometheus.config,grafana.config

# pull and recreate anything whose pinned tag moved
ansible-playbook -i inventory.yml playbook.yml --tags pihole.update
```

## 🧪 Testing

Every role has a molecule scenario under `extensions/molecule/<role>/`, run in
CI. Each run builds a systemd container from the official image, connects to it
over SSH as a sudo user, and converges the `docker` role plus the role under
test, so service containers run on a real Docker engine inside the test
container. The sequence is converge, idempotence (any `changed` fails), verify;
verify checks the service answers (metrics, readiness and health endpoints,
DNS queries, config checks of the rendered sing-box and xray configs).

`docker` runs on Debian 12, Debian 13 and Ubuntu 24.04; the service roles run
on Debian 13, since the distribution only matters for the engine install.

```bash
task molecule -- docker                       # all three distributions
task molecule -- prometheus debian13          # one distribution
task molecule -- pihole debian13 converge     # any molecule command
```

`task molecule` runs molecule in a controller container on the test network,
because Docker Desktop on macOS does not route to container IPs; it needs only
Docker. On Linux, `MOLECULE_DISTRO=debian13 molecule test -s grafana` works
directly after `pip install -r extensions/molecule/requirements.txt`,
`ansible-galaxy collection install -r extensions/molecule/requirements.yml` and
`ansible-galaxy collection install .`.

CI runs the scenarios whose role, or a role their `converge.yml` runs, changed
in a pull request; push to `main`, the Monday schedule and a manual run test
everything. Not covered: real VPN client traffic, TLS certificates (caddy gets
`molecule.test`), Telegram notifications, and arm64 in CI (local runs on Apple
Silicon cover it).

Linting matches CI, with the configs in `.config/`:

```bash
ansible-lint
yamllint -c .config/yamllint.yml .
```

## ⚠️ Gotchas

- **`singbox` and `xray` both default to listening on `:443`**, so pick one per
  host or move one of them to another port.

## 📄 License

- GPL-3.0-only

## 👤 Author Information

fLy0v3rH34d
