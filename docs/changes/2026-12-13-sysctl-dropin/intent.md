# Intent: kernel parameters survive a reboot on Debian 13

## Problem

The `xray`, `singbox` and `pihole` roles set kernel parameters with
`ansible.posix.sysctl` and its default `sysctl_file`, `/etc/sysctl.conf`.
Debian 13 (trixie) no longer applies `/etc/sysctl.conf` at boot: `systemd-sysctl`
reads only `sysctl.d` directories, and trixie's `/etc/sysctl.d/` holds just
`README.sysctl`, without the `99-sysctl.conf -> ../sysctl.conf` link that older
releases shipped.

So every value these roles set is live until the next reboot and then silently
reverts to the kernel default. The role reports `ok` until that reboot and
`changed` on the next run after it, and nothing in between shows the drift.

Seen on two Debian 13 hosts after a reboot: `net.mptcp.enabled` was back to `1`
while `/etc/sysctl.conf` said `0`, and stayed that way for about two days until
the next playbook run. `net.mptcp.enabled: 0` in `xray_tuning_config` is the
kernel-side mitigation for the MPTCP listener bug behind Xray-core#7291, so the
hosts were exposed for that window.

## Outcome

- On Debian 13, a value set through `xray_tuning_config`,
  `singbox_tuning_config` or pihole's IPv6 switch is still in effect after a
  reboot, with no playbook run in between.
- A second run of the role after the reboot reports `ok` for these tasks.
- Hosts already deployed by an older release converge on the next run, with no
  manual cleanup.

## Affected

- Roles: `xray`, `singbox`, `pihole` (the only three that set sysctls).
- Hosts: any Debian 13 host running these roles. Debian 12 and Ubuntu 24.04
  still read `/etc/sysctl.conf` at boot and are affected only by the
  change itself, not by the bug.
- Interfaces: no variable is added, renamed or removed.

## Constraints

- Must keep working on Debian 12 and Ubuntu 24.04, the other platforms in
  `meta/main.yml`.
- A stale value left in `/etc/sysctl.conf` must not override the new location on
  the releases that still read it.
- Idempotent: no `changed` on a re-run.

## Open questions

- Should the roles also remove their keys from `/etc/sysctl.conf` on hosts an
  older release wrote to? (Proposed: yes; see the spec.)
- `roles/dnscrypt/README.md` mentions IPv6 sysctls, but the role sets none. Fix
  the README here or separately? (Proposed: separately, out of scope.)

## Links

- XTLS/Xray-core#7291 (MPTCP listener mitigation)
