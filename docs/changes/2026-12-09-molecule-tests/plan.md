# Plan: molecule tests for every role, replacing Vagrant

Tier: feature. Spec: `spec.md` in this folder.

## Tasks

1. Harness copy: files `extensions/molecule/{config.yml,requirements.txt,requirements.yml}`, `inventory/{hosts.yml,group_vars/molecule.yml}`, `utils/image/{Dockerfile,entrypoint.sh}`, `utils/controller/{Dockerfile,run.sh}` and `utils/playbooks/{create,destroy}.yml`, all from `flyoverhead/server@2acf230`. Then adapt them:
   - the image gets a `molecule-docker:<tag>` name and `/var/lib/docker` and `/var/lib/containerd` volumes;
   - `create.yml` makes the `molecule` user with sudo and the key through `docker_container_exec`;
   - group_vars hold the connection on port 22 and the test values from the spec.

   Test: `task molecule -- docker debian13 create`, then `destroy`. Done when `ssh molecule@<ip> sudo true` works from the controller, and the container is removed afterwards.
2. `docker` scenario: files `extensions/molecule/docker/{molecule.yml,converge.yml,verify.yml}`; test `task molecule -- docker all`; done when converge, idempotence (0 changed) and verify pass on debian12, debian13 and ubuntu2404. Verify checks overlay2, the log options, the group and compose.
3. Monitoring scenarios: `node_exporter`, `alertmanager`, `prometheus` (prepare: docker, node_exporter, alertmanager) and `grafana`. Files `extensions/molecule/<role>/*`; test `task molecule -- <role> debian13`; done when each passes with the spec's verify.
4. DNS scenarios: `dnscrypt`, `pihole`. Test and done-when as in task 3.
5. VPN and web scenarios: `singbox`, `xray`, `torrserver`, `caddy`. Test and done-when as in task 3. Client configs land in the controller temp directory, and `git status` stays clean.
6. Role bugs the scenarios expose:
   - a small fix goes in this PR, with a CHANGELOG `Fixed` entry and a `## Deviations` line;
   - a larger one is recorded here and split out.
7. CI:
   - `.github/scripts/molecule-scenarios.sh` outputs a matrix `include` of `{scenario, distro}`;
   - `.github/workflows/ci.yml` gets `schedule`, `workflow_dispatch`, per-event concurrency and the `changes` and `molecule` jobs, and the lint job installs the test collections.

   Test: run the script locally for `push` and for `pull_request` with sample diffs (one service role, the docker role, a harness file, docs only), plus actionlint and shellcheck. Done when the pairs match the spec: 13 for all, `docker` alone gives 3 pairs, prometheus' dependencies are selected, docs only gives `[]`.
8. Vagrant removal:
   - delete `Vagrantfile` and `tests/` (there are no unit tests in this repo, so the whole directory goes);
   - Taskfile: keep only `molecule`;
   - drop `.vagrant` from `.gitignore`;
   - drop `.vagrant` and `Vagrantfile` from `galaxy.yml` `build_ignore`, and add `extensions` and `.github`.

   Test: `git grep -n -i vagrant -- ':!docs' ':!CHANGELOG.md'`. Done when it prints nothing.
9. Docs:
   - `README.md`: replace the Testing section with Molecule, change the Requirements line to Docker, and mention `task molecule`;
   - `CHANGELOG.md` section `## 2026-12-09`.

   Done when written. The Platform badge, the Supported OS table and the `meta/main.yml` Ubuntu entries change only after task 10 shows the Ubuntu job green.
10. CI run: push and open the PR on your explicit yes. Done when all 13 jobs pass. Then come the platform docs and the final squash into one signed commit.

## Verification

- `YAMLLINT_CONFIG_FILE=.config/yamllint.yml yamllint .`
- `ansible-lint -c .config/ansible-lint.yml`
- `shellcheck .github/scripts/molecule-scenarios.sh extensions/molecule/utils/controller/run.sh extensions/molecule/utils/image/entrypoint.sh`
- `actionlint .github/workflows/ci.yml`
- `task molecule -- docker all` and `task molecule -- <role> debian13` for each of the 10 service roles.
- `ansible-galaxy collection build`, then check that the tarball contains nothing from `extensions/`, `.github/` or `docs/`.
- pre-commit hooks pass on commit.
- CI: all 13 molecule jobs green on the PR.

## Deviations
- 2026-12-09, tasks 3–5: service scenarios run the `docker` role in `converge.yml`, not in `prepare.yml`. Service roles read `docker_path` and the other docker role defaults, which exist only within the same play. `prometheus` converges `node_exporter` and `alertmanager` in the same play for the same reason, and none of the scenarios has a `prepare.yml`. The selection script therefore reads role dependencies from `converge.yml`.
- 2026-12-09, task 7: a change under `roles/docker/` selects all 13 pairs, not 3, because every service scenario converges the `docker` role. A change to the `docker` scenario alone selects its 3 pairs.
- 2026-12-09, task 1: `create.yml` installs the key with `docker_container_copy_into` into a `molecule` user baked into the image, instead of creating the user with `docker_container_exec`. `mode_parse: octal_string_only` is required: the legacy parser read `'0600'` as decimal and sshd rejected the file.
- 2026-12-09, task 1: the entrypoint runs `mount --make-rshared /`. Docker leaves `/` private, and node_exporter's `/:/host:ro,rslave` mount refuses to start on a private `/`; on a real host, systemd makes it shared.
- 2026-12-09, task 2: verify accepts `overlayfs` as well as `overlay2`. Docker 29 defaults to the containerd image store, whose snapshotter reports `overlayfs`.
- 2026-12-09, spec: singbox and xray write client configs to `inventory_dir/files/clients`, which is gitignored as `extensions/molecule/inventory/files/`. The spec had overridden the whole `*_clients_config` dicts instead, which would copy most of the role defaults.
- 2026-12-09, task 6, fixed here: `docker` installs `python3-apt` before `package_facts`. `pihole` compares list counts as strings (ansible-core 2.19 renders them as integers, so the role was never idempotent). `dnscrypt`'s Quad9 source URL moved, and the old one returns 404.
- 2026-12-09, task 6, recorded and not fixed: the role defaults of `alertmanager` (empty telegram `chat_id`) and `singbox` (a `local` DNS server and an `out-direct` outbound referenced but not defined) don't produce a config the service accepts. The scenarios supply working values in `group_vars/molecule.yml`. Changing the defaults is a separate interface decision.
- 2026-12-09: the test image moves amd64 Ubuntu to `azure.archive.ubuntu.com` (flyoverhead/server PR #24). `archive.` and `security.ubuntu.com` share one backend pool, which served a fresh security index for hours while some backends returned 404 for its packages. The `docker` role doesn't manage apt sources, so this is done in the image instead of in host_vars.
- 2026-12-09, review: the `docker` verify compares `/etc/docker/daemon.json` log-opts with the role defaults and reads only the logging driver from the engine, because `docker info` does not expose log-opts. The caddy verify checks the redirect and the rendered `index.html` inside the container instead of fetching the HTTPS site, because ACME cannot issue a certificate for `molecule.test`. Every service verify also requires its container to be running with zero restarts (`utils/tasks/container_stable.yml`). Client configs go to `MOLECULE_EPHEMERAL_DIRECTORY` (the gitignore approach is dropped), and verify checks the exact count.
