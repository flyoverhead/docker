# Changelog

All notable changes to `flyoverhead.docker`.

## 2.9.1 - 2026-12-13

### Fixed

- **xray**, **singbox**, **pihole**: kernel parameters now survive a reboot on
  Debian 13. The roles wrote them to `/etc/sysctl.conf`, which Debian 13 no
  longer applies at boot, so every value reverted to the kernel default on the
  next reboot until the role ran again. This included `net.mptcp.enabled: 0`,
  the mitigation for the MPTCP listener bug (XTLS/Xray-core#7291). Each role now
  writes `/etc/sysctl.d/99-flyoverhead-<role>.conf` and removes its own keys
  from `/etc/sysctl.conf`; other keys there are kept, though the module
  rewrites that file in its `key=value` form. — @flyoverhead

  **Action:** none. The first run after upgrading reports `changed` for each
  moved key, then `ok`. On a Debian 13 host that rebooted since its last run,
  that first run also reapplies the values.

## 2.9.0 - 2026-12-10

### Added

- Molecule scenarios for every role (`extensions/molecule/`), run in GitHub
  Actions: `docker` on Debian 12, Debian 13 and Ubuntu 24.04, each service role
  on Debian 13 with a real Docker engine inside the test container. Verify
  checks that each service answers. `task molecule -- <scenario> [distro]`
  runs them locally with only Docker. `extensions/` and `.github/` are excluded
  from the built collection.
- Ubuntu 24.04 (noble) in every role's `meta/main.yml` platforms and the
  README, now that the `docker` scenario passes on it.

### Fixed

- **alertmanager**: the service no longer crash-loops on its defaults. The
  default `telegram` receiver carried empty credentials, which Alertmanager
  rejects (`missing chat_id`). It now has no `telegram_configs`, so alerts go
  nowhere until you configure one (README example). The receiver keeps its
  name, so `alertmanager_route_config` needs no change.
- **singbox**: the service no longer crash-loops on its defaults. The default
  route named a `local` DNS server and an `out-direct` outbound that were not
  defined. `singbox_server_config` now defines both.

Inventories that override `alertmanager_receivers_config` or
`singbox_server_config` replace these defaults whole and are not affected.

- **docker**: the role failed on hosts without `python3-apt` (minimal Debian
  and Ubuntu images): `package_facts` needs it. The detect step now installs
  it first.
- **pihole**: every run wiped and re-added the block and allow lists and
  rebuilt gravity. Since ansible-core 2.19 the expected list sizes render as
  integers and never equalled sqlite3's string output; they are compared as
  strings now.
- **dnscrypt**: with `quad_servers: true` (the default) a fresh install
  crash-looped: `https://www.quad9.net/quad9-resolvers.md` returns 404 and there
  is no cached copy to fall back on. The source now uses
  `https://quad9.net/dnscrypt/quad9-resolvers.md`, as upstream's example
  configuration does, with Quad9's GitHub copy as a second URL.

### Removed

- The Vagrant harness (`Vagrantfile`, `tests/`, `task deploy`/`provision`/
  `destroy`): the molecule scenarios replace it.

## 2.8.1

### Fixed

- **dnscrypt**: the running proxy kept an old blocklist forever once a run
  downloaded a newer one. `get_url` replaces the file, and the single-file bind
  mount kept pointing at the old inode, so the weekly refresh (which copied
  into the new file) and its SIGHUP never reached the proxy either. The
  blocklist now lives in `blocklists/`, mounted as a directory, and both the
  role and the cron job reload the proxy with SIGHUP after replacing it. The
  old top-level `blocked-names.txt` is removed and the container is recreated
  once for the new mount.

## 2.8.0

### Fixed

- A container left on an old image is now recreated by the next run. Every
  role's `detect` sets `<role>_container_update` when the running image does
  not carry the configured tag, but `update` only notified `recreate container`
  when the compose file changed. A run interrupted between writing the compose
  file and running handlers left the file current and the container old, and
  every later run reported `ok`. The compose task in `update` now reports
  changed whenever `<role>_container_update` is true.

### Added

- Every role removes the image its container ran before an update, once
  `recreate container` has replaced it (`remove previous image` handler). Only
  that image ID is removed; one still used by another container or tagged in
  another repository is kept, and the handler does not fail on it. Images
  replaced before this release are not touched; `docker image prune -a`
  reclaims them.

### Changed

- `community.docker` minimum is now `3.8.0` for `docker_image_remove`.

## 2.7.0

### Changed

- Image defaults moved to the current releases:

  | Role | Old | New |
  | --- | --- | --- |
  | alertmanager | `v0.34.2` | `v0.35.0` |
  | caddy | `2.11.7` | `2.11.9` |
  | grafana | `13.3.0` | `13.3.1` |
  | pihole | `2026.10.1` | `2026.11.0` |
  | prometheus | `v3.15.1` | `v3.16.0` |
  | torrserver | `MatriX.148` | `MatriX.150` |
  | xray | `26.10.31` | `26.11.9` |

  `dnscrypt` `2.1.20` and `node_exporter` `v1.12.1` are still the newest.
- **alertmanager**: `v0.35.0` removes `--enable-feature=auto-gomemlimit` (now
  `--auto-gomemlimit`) and requires a `name` on every eventrecorder output. The
  role sets neither.
- **xray**: `26.11.9` makes the `chrome` fingerprint the Chrome 155+ hello and
  moves `golang.org/x/net` to v0.62.0.
- **singbox** stays on `v1.13.21`, the newest 1.13 release; the 1.14 review is
  still open.

## 2.6.1

### Fixed

- **xray**, **singbox**: an image or compose change no longer leaves the host
  without a running proxy. The update stopped and removed the container in one
  handler and started the new one in a second. When the controller's SSH rode
  that same proxy, the first handler cut the session and the second never
  reached the host; the play ignored the unreachable host and xray stayed down
  until it was started by hand.

  The two handlers are replaced by one `recreate container` handler: `pull:
  always` fetches the new image while the old container still runs, then
  `recreate: always` swaps them. It and `restart container` run `async`, so
  the swap finishes even when the connection drops; only the status polling
  then reports the host unreachable.

### Changed

- **xray**, **singbox**: the `kill container` handler is gone, and with it
  `remove_images: local`. The previous image is no longer deleted on an
  update; `docker image prune` reclaims it.

## 2.6.0

### Changed

- Image defaults moved to the current releases:

  | Role | Old | New |
  | --- | --- | --- |
  | alertmanager | `v0.34.0` | `v0.34.2` |
  | caddy | `2.11.4` | `2.11.7` |
  | dnscrypt | `2.1.18` | `2.1.20` |
  | grafana | `13.1.4` | `13.3.0` |
  | pihole | `2026.07.2` | `2026.10.1` |
  | prometheus | `v3.14.0` | `v3.15.1` |
  | singbox | `v1.13.19` | `v1.13.21` |
  | torrserver | `MatriX.143` | `MatriX.148` |
  | xray | `26.7.28` | `26.10.31` |

  `node_exporter` stays on `v1.12.1`, still the newest release.
- **xray**: `26.10.31` is an upstream security release. It stops listening with
  MPTCP, which Go 1.24+ enables by default and which a Linux kernel bug makes
  remotely exploitable over IPv4. It also moves `golang.org/x/net` to v0.61.0.
- **xray**: `xray_tuning_config` sets `net.mptcp.enabled: 0`, closing the same
  hole for every process on the host. As with the other tuning keys, it only
  applies when `xray_tuning_config.enabled` is true.
- **singbox** stays on the 1.13 line. 1.14 changes undefined rule-set matching
  and hijacks interface DNS by default, so the role's config needs review first.

## 2.5.0

### Added

- **xray**: `xray_client_routing` overrides `routing` in one client's profile,
  keyed by client email, the same way `xray_client_inbounds` overrides
  `inbounds`. A client gets the override instead of
  `xray_clients_config.routing`, balancers included; `observatory` is not
  overridden. Clients that are not listed render exactly as before. The
  override can be derived from the shared routing, e.g. by filtering rules on
  `ruleTag`, so it does not drift from it.

## 2.4.0

### Added

- **caddy**: `caddy_service_config.site_prune` deletes files on the host that
  are no longer in `site_src`. The copy alone never deletes, so a static site
  generator's content-hashed assets piled up on every deploy. Off by default;
  check mode lists what would be deleted.
- **caddy**: `caddy_service_config.headers` sets response headers on the TLS
  site; a name starting with `-` removes a header. Empty by default.

### Changed

- **caddy**: the TLS site compresses responses with zstd or gzip.

## 2.3.0

### Added

- **caddy**: new role. Serves one static site with an automatically issued
  and renewed Let's Encrypt certificate. The TLS site binds to
  `127.0.0.1:8443` by default and plain HTTP on `:80` answers the ACME HTTP-01
  challenge and redirects to https. Built as a self-hosted REALITY target:
  a third-party target receives a mirror connection for every handshake, and
  its anti-DDoS can end up dropping the proxy server's address, which takes
  every client down at once.
- **xray**: `xray_server_config.reality_target` overrides the REALITY target
  (`vless_address:target_port` when empty), so the target can be a local site
  while `serverNames` keeps the public name.

### Changed

- The Vagrant example moves sing-box from 8443 to 9443, leaving 8443 to
  caddy's loopback TLS site.

## 2.2.1

### Fixed

- **Facts are read through `ansible_facts`.** The `docker` defaults
  (`ansible_distribution`, `ansible_distribution_release` in `docker_repo`)
  and the `prometheus` defaults (`ansible_hostname` as the `instance` label of
  every scrape job) used injected fact names, which ansible-core 2.21
  deprecates and 2.24 removes. Rendered values are unchanged.
- The example inventory no longer sets `ansible_hostname` in host_vars: the
  gathered fact always outranked it, so it never took effect.

## 2.2.0

### Added

- **xray**: client profiles render `xray_clients_config.observatory`, so a
  profile can carry a health-checked balancer (`routing.balancers` already
  rendered as part of `routing`).

## 2.1.3

### Fixed

- **all compose roles**: a `--check` run of a first deployment failed at the
  container handlers, because `docker_compose_v2` needs the project folder that
  a check run never creates (dnscrypt had this fixed in 2.1.2). Every
  `docker_compose_v2` handler now skips in check mode while the role's
  `<role>_container_exists` fact is false. An undefined fact (a tag-limited run
  that skipped `detect`) keeps the old behaviour, and the handler runs.
- **all compose roles**: `/etc/timezone` is no longer bind-mounted. Debian 13
  does not ship the file, so Docker created an empty directory on the host and
  mounted that. `TZ` and `/etc/localtime` already carry the zone. Most roles
  render the compose file only on install or image update, so this takes
  effect then. dnscrypt also renders it in `config`, so its next run recreates
  the container.

## 2.1.2

### Fixed

- **dnscrypt**: a `--check` run of a first deployment with `blocked_names_url`
  set failed at the blocklist download, because a check run never creates the
  service folder. The download and the container handlers are now skipped in
  check mode until the container exists.

## 2.1.1

### Fixed

- **dnscrypt**: the weekly blocklist refresh never reached the running proxy.
  dnscrypt-proxy's hot reload watches the config directory, which never sees
  a change made through a single-file bind mount. The refresh job now sends
  SIGHUP after the in-place copy, and `enable_hot_reload` is no longer set.
- **dnscrypt**: the refresh-job task ran (as `state: absent`) on hosts
  without a blocklist, and `ansible.builtin.cron` fails there when `crontab`
  is not installed. It is now skipped unless `blocked_names_url` is set.

## 2.1.0

### Added

- **dnscrypt**: `anonymized_routes` and `skip_incompatible` (the four relays
  previously hardcoded are the default), `blocked_names_url` with a weekly
  refresh job, `blocked_query_response`, `cache_min_ttl`/`cache_max_ttl`.
  The compose file is now also rendered in `config`, so enabling the
  blocklist on an existing container recreates it with the new mount.

### Removed

- **dnscrypt**: the host-wide IPv6 sysctl toggle. Hosts keep whatever value
  the role last set.

## 2.0.3

### Fixed

- **xray**: a tag-limited run could never change the xray image. The `update`
  include passed its tags without an `apply:` block, so `update | docker-compose
  file` was filtered out, `docker-compose.yml` kept its old `image:` line, and
  the restart handlers brought back the same image while the play reported
  success. `update` now applies `xray.docker` to its tasks, as `install` and
  `config` already did.

### Added

- `examples/`: a sanitized inventory and playbook based on a working
  deployment.

## 2.0.2

### Changed

- Collection README only. Status badges for the collection version,
  ansible-core requirement, license, supported platform and role count, and
  section headings in an order shared with `flyoverhead.server` and
  `flyoverhead.hosting` so the three read as one set. The role table and the
  role-structure table moved into collapsible blocks, and the `:443` collision
  between `singbox` and `xray` was promoted from a trailing paragraph to a
  Gotchas section. No role, task, template or default changed; releasing it
  only so the README that ships in the Galaxy tarball matches the repository.

## 2.0.1

### Fixed

- **Check mode**: `ansible-playbook --check --diff` now completes against a host
  this collection has already converged. Every role performed state discovery
  with modules ansible-core does not execute in a check run and then
  dereferenced the registered result unconditionally, so the play aborted on an
  undefined attribute. Nothing in the collection had ever set `check_mode`.
- **xray**: a check run failed in `detect.yml` even against a fully converged
  host. `detect | derive public key from private key` runs a one-shot container,
  and `community.docker.docker_container` does not run it in a check run, so
  `xray_public_key` came out empty, `xray_server_keys_exists` turned false, and
  `config.yml` walked into `server.yml` to reissue the REALITY keypair -- where
  it failed on `xray_keys.container.Output`. That is the exact reissue the tag
  assert in `detect.yml` exists to prevent. The derivation now carries
  `check_mode: false`: `xray x25519 -i` only computes, and the `-runtime`
  container is one-shot and cleaned up.
- **pihole**: the three `SELECT COUNT(*)` list probes in `config.yml` are
  `ansible.builtin.command`, which skips itself in a check run unless given
  `creates`/`removes`, leaving `changed_when` no `stdout` to compare against --
  so a check run called the lists converged whatever the `*.list` files held.
  They now carry `check_mode: false`. The DELETE/INSERT handlers still skip, so
  `gravity.db` is never written in a check run.

### Changed

- **singbox**, **xray**: secret generation is now explicitly skipped in a check
  run (`when: not ansible_check_mode`) and the consuming `set_fact` substitutes
  `CHECK-MODE-PLACEHOLDER-*` values. A check run can therefore preview a newly
  added client or a first deployment instead of failing on the missing container
  output, and it never mints a real UUID, short id or keypair.
- Every role README gained a `## Check mode` section stating what a check run
  covers and what it cannot -- notably that the container roles need a reachable
  docker daemon for detection, so check mode does not work against a host that
  does not have the engine yet.

## 2.0.0

Synchronization release: every role brought onto one structure, one set of
conventions and current upstream images.

### Breaking changes

- **pihole**: migrated to Pi-hole v6 (`2024.07.0` -> `2026.07.2`). Every v5
  environment variable was renamed to the `FTLCONF_*` scheme, so
  `pihole_service_config` changed with it: `dnsmasq_listening_address` became
  `dns_listening_mode` (`LOCAL`/`SINGLE`/`BIND`/`ALL`/`NONE`), `web_address` was
  removed, and `etc_dnsmasq_d` was added for the v5 migration start. See the
  role README for the full mapping. Back up the data directory first.
- **torrserver**: switched from `ksey/torrserver:latest` (last built 2022,
  moving tag) to upstream `ghcr.io/yourok/torrserver:MatriX.143`. Container
  paths changed from `/TS/db` to `/opt/ts/config`; the host directory is
  unchanged, so `torrserver.db` survives.
- **grafana**: switched from `grafana/grafana-oss` to `grafana/grafana`. The
  `grafana-oss` mirror stopped receiving tags after `13.0.2`. Provisioned
  dashboards moved from `/var/lib/grafana/dashboards` to
  `/etc/grafana/dashboards` so they no longer nest inside the data volume.
- **singbox**: `singbox_server_config.tag` added and rendered onto the inbound;
  credential readback now locates the inbound by that tag. `route.rules` must be
  an explicit `[]`. The `box.log` bind mount was replaced by a `data` volume
  mounted at the container working directory.
- **collection**: `ansible.posix` and `community.general` are now declared
  dependencies. They were always required by the roles but never declared, so a
  `ansible-galaxy collection install` of this collection alone left the
  `sysctl` and `pam_limits` tasks unable to run.

### Fixed

- Image updates never took effect. Every role's `update.yml` notified a handler
  using `state: restarted`, which maps to `docker compose restart` and keeps the
  existing container and image. Added a `recreate container` handler using
  `docker compose up` with `pull: always` and `recreate: always`.
- `start container` handlers ran without `become` in eight roles while the
  matching `restart` handler had it, so a first deployment depended on the
  connection user's docker group membership having already taken effect.
- `docker_container_info` in every `detect.yml` ran without `become`, for the
  same reason.
- **dnscrypt**, **pihole**: `when` conditions tested an undefined `services`
  variable instead of `ansible_facts.services`, so the avahi, dnsmasq and
  systemd-resolved handling silently never ran.
- **singbox**: a client carrying its own `uuid`/`short_id` inherited the
  credentials generated for the previous client in the loop, handing two clients
  the same UUID. Generated facts are now reset per iteration.
- **singbox**: `client.yml` built `{'name': item}` from a mapping, so the client
  name became a dict — breaking the rendered inbound and the client profile
  filenames.
- **singbox**: `singbox_inactive_clients` matched a list of mappings against
  client names with `rejectattr('name', 'in', ...)`, so every active client was
  treated as inactive. Configured clients are now normalized first.
- **singbox**: `singbox_all_clients` was built as `a + b | sort`, which sorts
  only `b` because Jinja binds a filter tighter than `+`. A reissued client was
  appended rather than substituted, doubling the inbound and leaving one task
  reporting changed forever.
- **singbox**: the one-shot `generate reality-keypair` container was named after
  the service, colliding with the running container.
- **singbox**: credential readback searched the deployed `tls` block for
  `vless_address`, so changing that address silently reissued the keypair and
  every client credential. It now locates the inbound by tag and fails loudly
  when it cannot, and refuses to continue when `config.json` holds a private key
  with no recoverable public key.
- **singbox**, **xray**: `server.j2` and `client.j2` emitted a trailing comma
  whenever the last optional section was empty. `log` is now rendered last and
  unconditionally.
- **grafana**: `datasources.j2` provisioned `secureJsonData` with literal
  `"..."` placeholders for the TLS cert, key and CA.
- **grafana**: two tasks shared the name
  `config | grafana datasources and dashboards folders`.
- **grafana**: dropped `grafana-simple-json-datasource` from the default plugin
  list; it is deprecated and no longer in the catalog.
- **prometheus**: `embedded-exporter.yml` had a `prometheus_target_interval_length_seconds`
  metric misspelled as `rometheus_...`, so the "target scraping slow" alert
  could never fire, plus a stray quote in a rule description.
- **pihole**: `changed_when: pihole_data_dir_result.uid != 999` compared the
  data directory's owner against a uid the container never uses, reporting
  changed on every run. Two tasks also shared the name `install | run handlers`.
- **xray**: `meta/main.yml` described the role as "Sing-Box VPN docker service
  deployment".
- **docker**: `meta/main.yml` declared `license: Docker`; **grafana** declared
  the invalid `license: AGPL-3.0-only, Apache-2.0`.

### Added

- Persistent data volumes where state was previously lost on every image
  update: `prometheus` (TSDB), `alertmanager` (silences and notification log)
  and `grafana` (`grafana.db`). Each is owned by the uid its image runs as,
  exposed as `<role>_service_config.uid`.
- `--storage.tsdb.path` and `--storage.path` in `prometheus_command` and
  `alertmanager_command`: the compose `command` replaces the image `CMD`
  outright, so without them both services wrote to a relative path outside the
  mounted volume.
- `prometheus_service_config.retention_time`, defaulting to `30d`.
- Consistent tags on every role: `<role>.detect`, `<role>.install`,
  `<role>.update`, `<role>.config`. Each include carries `apply.tags` mirroring
  its own tags, without which a tagged run expands the include and then filters
  out everything inside it.
- `singbox_client_inbounds`, mirroring `xray_client_inbounds`.
- `docker_daemon_config`: `/etc/docker/daemon.json` is now templated from a
  mapping instead of a static file.
- `docker_installed_version` fact.
- `python3-requests` in `docker_repo.requirements`.
- `{{ ansible_managed | comment }}` headers on every rendered file, `owner`,
  `group` and explicit `mode` on every file and template task, and `backup: true`
  on configuration files.
- `build_ignore` in `galaxy.yml`, so the test harness and editor droppings stay
  out of the built artifact.

### Changed

- Image tags updated: alertmanager `v0.27.0` -> `v0.34.0`, node_exporter
  `v1.8.2` -> `v1.12.1`, prometheus `v3.0.0` -> `v3.14.0`, grafana `10.4.12` ->
  `13.1.4`, dnscrypt `v2.1.5` -> `2.1.18`, sing-box `v1.12.9` -> `v1.13.19`,
  xray `26.3.23` -> `26.7.28`. Grafana dashboard 1860 pinned to revision 45.
- `config.json` in both VPN roles is now mode `0600`, and client profiles on the
  controller `0600` in a `0700` directory. Both images run as root, so the
  tighter mode costs nothing.
- `min_ansible_version` raised from `2.13` to `2.16` in every role, matching
  `meta/runtime.yml`. Platforms are now `bookworm` and `trixie`.
- All roles declare `license: GPL-3.0-only` — the licence of the role, not of
  the upstream project it deploys.
- `singbox` and `xray` inherit `docker_restart_policy` and `docker_timezone`
  like the other roles instead of hardcoding them. `network_mode` stays `host`
  deliberately, with the reason recorded in the defaults.
- Test harness: `tests/group_vars/xray.yml` still referenced
  `xray_service_config`, `xray_geofiles` and `protocol`-keyed clients, none of
  which the role has used for several releases. Rewritten against the current
  variables, `tests/group_vars/singbox.yml` added, and `tests/playbook.yml` now
  applies the `docker` role it always depended on.
- Every role README documents its tags, the facts it sets and the host-level
  changes it makes.

## 1.1.0

- Refactor collection

## 1.0.0

- Add collection
