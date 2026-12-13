# Plan: kernel parameters survive a reboot on Debian 13

Tier: feature. Spec: `spec.md` in this folder.

## Tasks

1. **Test image gets procps.** File `extensions/molecule/utils/image/Dockerfile`
   (add `procps` to the package list). Test: none of its own; tasks 2 and 3 use
   it. Done when `task molecule -- xray debian13 converge` reaches the role with
   `/usr/sbin/sysctl` present in the container.

2. **Reproduce (locked test).** Files:
   - `extensions/molecule/utils/tasks/sysctl_persists.yml`: given
     `molecule_sysctl_key` and `molecule_sysctl_value`: write a different value
     to `/proc/sys/<key>`, run `/usr/lib/systemd/systemd-sysctl`, assert the
     live value equals `molecule_sysctl_value`, assert `/etc/sysctl.conf` (if
     present) has no line for the key.
   - `extensions/molecule/{xray,singbox,pihole}/verify.yml`: include it for the
     role's key(s).
   - `extensions/molecule/inventory/group_vars/molecule.yml`: enable
     `xray_tuning_config` (`net.ipv4.tcp_fin_timeout: 30`) and
     `singbox_tuning_config` (`net.ipv4.tcp_keepalive_intvl: 30`), both with
     `system_limits: []`. pihole keeps its default `ipv6_support: false`
     (the three `disable_ipv6` keys, value `1`).
   - `extensions/molecule/xray/prepare.yml` and `xray/molecule.yml`: a prepare
     step that writes `net.ipv4.tcp_fin_timeout=60` to `/etc/sysctl.conf`, as
     an older release would leave it.
   Lock `sysctl_persists.yml` and the three `verify.yml` in
   `.superpowers/sdlc-state.json`. Done when, on the unfixed roles,
   `task molecule -- xray debian13` fails at the persistence assert and
   `task molecule -- xray debian12` fails at the `/etc/sysctl.conf` assert.

3. **xray fix.** Files `roles/xray/vars/main.yml` (`xray_sysctl_file`),
   `roles/xray/tasks/config.yml` (cleanup task with `state: absent`,
   `sysctl_file: /etc/sysctl.conf`, `reload: false`, before the set task; set
   task gets `sysctl_file: '{{ xray_sysctl_file }}'`). Test: xray scenario.
   Done when `task molecule -- xray all` passes, idempotence included.

4. **singbox fix.** Same change in `roles/singbox/vars/main.yml` and
   `roles/singbox/tasks/config.yml`. Done when `task molecule -- singbox debian13`
   passes.

5. **pihole fix.** Same change in `roles/pihole/vars/main.yml` and
   `roles/pihole/tasks/install.yml` (the cleanup keeps `sysctl_set` off; the
   set task keeps `sysctl_set: true`). Done when
   `task molecule -- pihole debian13` passes.

6. **Docs.** `roles/{xray,singbox,pihole}/README.md`: say where the values are
   written. `CHANGELOG.md`: a `## 2026-12-13` section, `### Fixed`, with the
   upgrade note (first run reports `changed` for the moved keys). Done when the
   READMEs name `/etc/sysctl.d/99-flyoverhead-<role>.conf`.

## Verification

- `task molecule -- xray all` (debian12, debian13, ubuntu2404)
- `task molecule -- singbox debian13`
- `task molecule -- pihole debian13`
- `pre-commit run --all-files` (yamllint, ansible-lint, gitleaks and the rest
  of `.pre-commit-config.yaml`)
- CI on the PR: every scenario pair, since the image and
  `inventory/group_vars/molecule.yml` are harness paths.

## Evidence

Before the fix (task 2), with prepare, converge and idempotence successful:

```
xray debian13  verify | net.ipv4.tcp_fin_timeout | value survives a reboot
               FAILED: net.ipv4.tcp_fin_timeout is 59 after systemd-sysctl, expected 30
xray debian12  verify | net.ipv4.tcp_fin_timeout | key is not left in /etc/sysctl.conf
               FAILED: net.ipv4.tcp_fin_timeout is still set in /etc/sysctl.conf
```

After the fix: `xray all` (debian12, debian13, ubuntu2404), `singbox debian13`
and `pihole debian13` pass every action, idempotence included; both asserts run
and pass for every key on every host. The cleanup task reports `changed` in
converge where prepare seeded `/etc/sysctl.conf`, and `ok` on the idempotence
run.

`pre-commit run --all-files`: ansible-lint, yamllint and the file checks pass.
`gitleaks` (`gitleaks-run` wrapper not installed) and `terraform_tflint`
(`tflint` not installed) cannot run on this workstation; `gitleaks dir` run
directly reports no findings in any changed file.

## Deviations

- 2026-12-13, review: drop-in prefix `90-` became `99-flyoverhead-`, so the role's
  value is not overridden by `91-*`…`99-*` image or package drop-ins on Debian 12
  and Ubuntu 24.04 (spec updated). singbox and pihole scenarios gained a
  `prepare` that seeds `/etc/sysctl.conf`, so their cleanup is tested too.
