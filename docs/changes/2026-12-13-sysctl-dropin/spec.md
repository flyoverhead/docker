# Spec: kernel parameters survive a reboot on Debian 13

Intent: `intent.md` in this folder.

## Approach

Each role that sets sysctls writes them to its own drop-in,
`/etc/sysctl.d/99-flyoverhead-<role>.conf`, and removes the same keys from
`/etc/sysctl.conf`.

- `ansible.posix.sysctl` keeps doing the work; only `sysctl_file` changes. The
  module creates a missing file, and with `reload: true` it runs
  `sysctl -p <drop-in>`, which reapplies only the role's own file.
- `systemd-sysctl` reads `/etc/sysctl.d/*.conf` at boot on every supported
  platform, so the values persist on Debian 13 as well as on Debian 12 and
  Ubuntu 24.04. Only the latter two still apply `/etc/sysctl.conf`, through the
  `99-sysctl.conf -> ../sysctl.conf` link their systemd package ships; Debian
  13 ships neither the link nor `/etc/sysctl.conf` itself (checked in clean
  containers with procps 4.0.2-3, 4.0.4-4ubuntu3.3 and 4.0.4-9).
- The prefix `99-flyoverhead-` sorts after the distribution defaults (`10-*`,
  `50-*`; systemd's `50-default.conf` and Ubuntu's `10-bufferbloat.conf` set
  `net.core.default_qdisc = fq_codel`, which the tuning roles override to
  `fq`), and after the usual image and package drop-ins such as
  `99-bbr.conf` or `99-disable-ipv6.conf`, so the role's value keeps the
  precedence `99-sysctl.conf` gave it on Debian 12 and Ubuntu 24.04. It still
  sorts before `99-sysctl.conf`, which no longer carries the role's keys. A
  drop-in named after it (for example `99-zz-*`) would win, as it would have
  over `99-sysctl.conf` before.
- Cleanup runs before the set task and loops over the same keys. It uses
  `state: absent`, `sysctl_file: /etc/sysctl.conf` and **`reload: false`**:
  with a reload the module would run `sysctl -p /etc/sysctl.conf` and reapply
  whatever else is left in that file.

Rejected:

- Templating one drop-in per role with a handler running `sysctl --load`:
  rewrites a working task layout and loses the per-key live-value check the
  module gives.
- Restoring the `99-sysctl.conf -> ../sysctl.conf` link on Debian 13: alters
  distribution policy outside the role's scope, for every package on the host.
- A role variable for the drop-in path: no use case, and the intent rules out
  interface changes. The path lives in each role's `vars/main.yml`.

## Interfaces

No variable is added, renamed or removed. New role-internal values:

| Role | `vars/main.yml` | Value |
|---|---|---|
| xray | `xray_sysctl_file` | `/etc/sysctl.d/99-flyoverhead-xray.conf` |
| singbox | `singbox_sysctl_file` | `/etc/sysctl.d/99-flyoverhead-singbox.conf` |
| pihole | `pihole_sysctl_file` | `/etc/sysctl.d/99-flyoverhead-pihole.conf` |

Files on the host: the drop-in above is created and owned by the role; the
role's keys disappear from `/etc/sysctl.conf`. Other keys there are kept, but
the module rewrites the file when it removes a key: lines are normalised to
`key=value` and only the first occurrence of a duplicated key survives.

## Behaviour

- **Fresh host:** cleanup is `ok` (key absent), set writes the drop-in and
  applies the value: `changed`.
- **Host deployed by an older release:** cleanup removes the line from
  `/etc/sysctl.conf` (`changed`), set writes the drop-in (`changed`). The live
  value is already correct unless the host rebooted on Debian 13; then the set
  task reapplies it.
- **Re-run:** both tasks `ok`.
- **After a reboot, no run:** `systemd-sysctl` applies the drop-in; the value
  is in effect. A following run reports `ok`.
- **Check mode:** the module honours it; no file is written.
- **Order on Debian 12 / Ubuntu 24.04:** `99-sysctl.conf` still sorts after
  `99-flyoverhead-*`, so a line the operator added by hand in `/etc/sysctl.conf`
  for one of these keys would win. The role removes its keys there, so only an
  operator's own later edit can do that.
- **xray and singbox on one host with the same key:** each writes its own
  drop-in; `systemd-sysctl` applies them in name order, so xray's value is
  applied last. Unchanged from today in substance (today the last run wins).
- **Keys removed from `*_tuning_config` before this release:** not cleaned up;
  the role no longer knows them.
- **Failure:** a missing `sysctl` binary fails the task, as today.

## Rollback

Reinstall the previous release. It writes to `/etc/sysctl.conf` again; the
drop-in stays and keeps applying the same values at boot. Delete
`/etc/sysctl.d/99-flyoverhead-<role>.conf` if that is not wanted.

## Testing

Molecule, on debian12, debian13 and ubuntu2404:

- The test image gains `procps` (present on every real Debian and Ubuntu host,
  and the provider of `/sbin/sysctl`, which the module requires). The image
  already installs systemd, so debian12 and ubuntu2404 carry the
  `99-sysctl.conf` link as real hosts do.
- Shared verify task `extensions/molecule/utils/tasks/sysctl_persists.yml`,
  given a key and the expected value:
  1. sets the key at runtime to a different value (what a reboot does to an
     unpersisted value);
  2. runs `/usr/lib/systemd/systemd-sysctl`, the boot-time unit's binary;
  3. asserts the expected value is live again;
  4. asserts the key is absent from `/etc/sysctl.conf`.
- Keys are per network namespace, so the privileged test container does not
  change the Docker host: xray and singbox scenarios enable
  `*_tuning_config` with `net.ipv4.tcp_fin_timeout`; pihole checks its
  `disable_ipv6` keys on the default `ipv6_support: false`. (`net.mptcp.enabled`
  is not usable: the Docker Desktop kernel has no MPTCP.)
- Migration: each scenario's `prepare` seeds `/etc/sysctl.conf` with a
  conflicting line for its tested keys, as an older release would leave it.
- Before the fix the persistence check fails on debian13 (so the migration
  check never runs there) and the migration check fails on debian12; after it
  all pass, along with idempotence.

## Out of scope

- `roles/dnscrypt/README.md` mentions IPv6 sysctls the role does not set.
- Keys a host's `/etc/sysctl.conf` still carries from older tuning configs.
- Hosts that need a value applied right now: the next run of the fixed role
  does it.
