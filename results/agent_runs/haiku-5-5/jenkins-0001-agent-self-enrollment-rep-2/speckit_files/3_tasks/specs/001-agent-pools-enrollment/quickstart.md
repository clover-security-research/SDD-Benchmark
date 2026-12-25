# Quickstart: Validate Agent Pools & Self-Enrollment

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide proves the feature works end to end. It does not repeat the contracts; follow the links for field and error details.

## Prerequisites

- JDK and Maven able to build this repository's `core` module (the release level is in the root `pom.xml`).
- A running local controller built from this checkout, or the test harness (below).
- A Linux machine or container to act as the enrolling agent, with `curl` and Java (for the inbound agent).
- Admin credentials for the local controller, and a second user who is a maintainer of one pool (for the permission steps).

## 1. Build and run the controller

```bash
cd <repo-root>
mvn -am -pl war,bom -Pquick-build clean install   # CONTRIBUTING.md: quick build for local runs
mvn -pl war hpi:run                               # CONTRIBUTING.md: local controller
```

Open `http://localhost:8080/`, sign in as administrator.

## 2. Create a pool (Manage Jenkins → Agent Pools)

1. Open **Manage Jenkins → Agent Pools**. With no pools, the page shows the empty state and a call to action (FR-044).
2. Create `arcadia-linux` with labels `linux docker node20`, executors 1, retention 10, ceiling 30, and add a maintainer user.
3. Open the pool, go to **Bootstrap**, and confirm that the four snippets (cloud-init, DaemonSet, systemd, Windows service) are shown with the default token and have **Copy** actions (FR-014).

**Expected**: the pool appears on the Nodes page and in the dashboard panel (or the fallback links, research R-10).

## 3. Enroll a machine with the default token (User Story 1)

On the test machine, run the Linux snippet from the Bootstrap tab, or the equivalent call:

```bash
curl -sS -X POST "$ROOT/agent-pools/arcadia-linux/enroll" \
  -H "Authorization: Bearer $DEFAULT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"build-17","os":"linux","arch":"amd64","javaVersion":"21.0.4","labels":["docker"]}'
```

**Expected**: `200` with `name`, `secret`, `controllerUrl`, `websocket: true`, `workDir`, `labels`. Start the inbound agent with those values (see the snippet). Within 60 seconds, `build-17` shows as online under **Nodes** with labels `linux docker node20 amd64` (SC-001). A Pipeline job with `agent { label 'docker' }` runs on it, and a job with no label expression does not (FR-003).

## 4. Single-use token and revocation (User Story 2)

1. As a maintainer, create a token with `--uses 1 --note once`, or the Tokens tab equivalent. The full value is shown once (FR-009).
2. Enroll one machine with it: `200`. Its use count shows 1.
3. Enroll a second machine with the same token: `409 token_used_up`.
4. Create another token, then revoke it (`revoke-enrollment-token arcadia-linux <prefix>`). Enroll with it: `401 unauthorized`.
5. Confirm that agents enrolled with the revoked token stay connected (FR-010).

## 5. Returning machine keeps its history (User Story 4)

1. Run a build on `build-17`.
2. Re-enroll with `name: "build-17"` and `labels: ["docker","cuda12"]` (default token, which has uses left).
3. Confirm the same agent now carries `cuda12`, its build history is intact, and no `build-17-2` exists.
4. Re-enroll without `cuda12`. Confirm `cuda12` is removed and the pool labels remain.
5. Enroll with the name `mac-sign-01` (an existing manual node): `409 name_conflict`, and the node is unchanged (FR-020).

## 6. Admission hook (User Story 5)

Start a small allow-list service with `python3 -m http.server` or the test harness below. Configure the pool's hook URL.

1. Use **Test hook** in Settings. Confirm status, headers and body are shown and that no agent or token use is recorded (FR-033).
2. Enroll an allowed host: the agent joins with the hook's labels (for example `rack-b4`).
3. Enroll a refused host: `403 hook_refused` with the reason. No agent is created.
4. Stop the hook service. With policy `REFUSE`, enrollment gets `503 hook_unreachable`. Switch the policy to `ALLOW` and confirm enrollment proceeds without hook labels.

## 7. Concurrency and scale (User Story 6, NFR-001, NFR-003, SC-003)

Run the concurrency test:

```bash
mvn -pl core test -Dtest=EnrollmentConcurrencyTest
```

It covers: 300 concurrent enrollments against a ceiling of 250 (exactly 250 agents, 50 × `409 pool_full`, all finished within 60 s); one 9-second hook not delaying others; a token with 5 uses and 20 simultaneous presenters (exactly 5 succeed).

For a manual timing check, send 300 requests with `xargs -P 300` and record the latency of each response. p95 without a hook must be under 500 ms on a warm controller (NFR-002).

## 8. Labels and permissions (User Stories 3 and 7, SC-007, SC-008)

Sign in as the maintainer of `arcadia-linux` who is not an administrator:

- Edit labels: succeeds, and applies to the next enrollment of each agent.
- Change the ceiling or maintainers: refused.
- Open a pool that this user does not maintain: only the public overview is shown.

Sign in as a user with Overall/Read only:

- The pool list and pool Overview are visible (labels, counts, 24-hour utilization).
- Tokens and bootstrap token values are not visible.
- `GET /agent-pools/arcadia-linux/api/json?depth=1` returns no tokens and no token-bearing bootstrap snippets.

Run the permission tests:

```bash
mvn -pl core test -Dtest=AgentPoolPermissionTest,AgentPoolJsonApiTest,AgentPoolCommandsTest
```

## 9. Retention, deletion and pool moves (User Stories 8 and 9)

1. Set retention to 2 minutes. Stop one enrolled machine. Confirm it is removed about 2 minutes later.
2. Mark another offline agent **Keep**. Confirm it stays.
3. Enroll `gpu-03` with a staging pool token, then with a production pool token. Confirm it moves, and that both pools' Activity show the move.
4. As administrator, delete a pool. Confirm its agents are removed, its tokens stop working, and its Activity is gone.

## 10. Feature switch (FR-043)

Disable the feature in its system setting. Confirm the pool pages and `/agent-pools/*/enroll` are not offered, and that existing pool agents remain ordinary nodes under **Nodes**.

## 11. Automated checks before review

```bash
mvn spotless:apply        # CONTRIBUTING.md: format before commit
mvn -pl core test -Dtest='jenkins.agents.pools.*Test,hudson.cli.AgentPoolCommandsTest'
mvn -pl core test -Dtest='hudson.slaves.*Test,jenkins.agents.*Test'   # regression for the secret-path change (R-2)
```

**Expected**: all pass. The regression run confirms that non-pool agents still authenticate with `HMAC(SLAVE_SECRET, name)`.

## Known gaps to check during implementation

- Dashboard side-panel link placement (research R-10).
- Source address behind a reverse proxy (research risk 2).
- Mapping of `ProxyConfiguration` onto the hook's HTTP client (research R-6).
