# Plan: alertmanager and singbox start with their defaults

Tier: standard. Found by the molecule scenarios (docs/changes/2026-12-09-molecule-tests/, Deviations, task 6).

## Problem

With their defaults, both services crash-loop on a fresh install:

| Role | Default | Service error |
|---|---|---|
| alertmanager | `telegram` receiver with empty `bot_token` and `chat_id` (rendered as `0`) | `missing chat_id` |
| singbox | `route.default_domain_resolver.server: local` and `route.final: out-direct`, but `dns.servers: []` and `outbounds: []` | `default domain resolver not found: local`, then `default outbound not found: out-direct` |

Both variables are whole dicts or lists that an inventory replaces outright. Anyone
running these roles today overrides them, so changing the defaults does not change a
working deployment.

## Design

- **alertmanager**: the default `telegram` receiver has no `telegram_configs`, so
  alerts route to a receiver that sends nothing until the user configures one. The
  receiver keeps its name, so `alertmanager_route_config.receiver: telegram` and
  inventories that override only the receivers keep working. The README example
  stays the way to enable Telegram.
- **singbox**: `singbox_server_config.dns.servers` gets `{type: local, tag: local}`
  and `outbounds` gets `{type: direct, tag: out-direct}`, the two objects the
  default route already names.

## Tasks

1. **Reproduce.** In `extensions/molecule/alertmanager/verify.yml`, add a test that
   renders the role's `alertmanager.yml.j2` with the role-default receivers into the
   config directory and runs `amtool check-config` on it in the container. In
   `group_vars/molecule.yml`, drop the `singbox_server_config` override.
   Done when both scenarios fail for the errors above.
2. **alertmanager**: change `roles/alertmanager/defaults/main.yml`.
   Done when the alertmanager and prometheus scenarios pass.
3. **singbox**: change `roles/singbox/defaults/main.yml`.
   Done when the singbox scenario passes.
4. **Docs**: role READMEs if they describe the defaults; a CHANGELOG `2026-12-10`
   Changed/Fixed entry.

## Verification

- `task molecule -- alertmanager debian13`, `-- prometheus debian13`, `-- singbox debian13`
- yamllint and ansible-lint with `-c .config/ansible-lint.yml` (if present)
- CI on the PR: all 13 pairs, because `inventory/group_vars/molecule.yml` is a harness path.

## Evidence

Before the fix (task 1), `task molecule -- <scenario> debian13`:

```
alertmanager  verify | amtool accepts it
              FAILED: missing chat_id or chat_id_file on telegram_config
singbox       converge | sing-box | start container: application not healthy after 1m0s
              docker logs sing-box: FATAL create service: initialize inbound[0]:
              default domain resolver not found: local
```

After the fix: alertmanager, singbox and prometheus pass on debian13, including idempotence.

## Deviations

- 2026-12-10, verification: CI runs all 13 pairs, not 3. Dropping the singbox override touches `inventory/group_vars/molecule.yml`, which the selection script treats as harness.
