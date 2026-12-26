# Quickstart: validating Agent Pools & Self-Enrollment

A run guide for proving the feature works end to end once it is implemented. Wire formats are in [contracts/](./contracts/); entities in [data-model.md](./data-model.md).

## Prerequisites

- JDK 21 or 25, Maven 3.9.6+, as in `CONTRIBUTING.md`.
- `curl` and `jq` for the manual scenarios.

## Build and start a development controller

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl war hpi:run
```

Jenkins is at <http://localhost:8080/jenkins/>. In **Manage Jenkins → System**, set *Jenkins URL* (enrollment answers `503 controller_url_not_configured` without it). Enable security with at least three users: an administrator `admin`, a user `maya` (will be a maintainer) and a user `rob` (read access only).

```sh
J=http://localhost:8080/jenkins
```

## Automated checks

```sh
# pure logic (names, labels, destination policy, tokens, redirects)
mvn -pl core test -Dtest='jenkins.agents.pools.**'

# behaviour on a running Jenkins, including a real inbound WebSocket agent
mvn -pl test test -Dtest='jenkins.agents.pools.**'

# front end
yarn lint && yarn test
```

Expected: all green. The `test` module suite includes the concurrency, permission and hook-destination scenarios listed under "Security checks" below.

## Scenario 1 — pool, token, enrollment, build (US1, US2, US3)

1. As `admin`: **Manage Jenkins → Agent Pools → New pool**: name `demo`, labels `linux docker`, ceiling `2`, maintainer user `maya`.
   Expected: pool page with tabs Overview, Agents, Tokens, Bootstrap, Activity, Settings.
2. As `maya`: **Tokens → Create token** (single use, 24 hours, note `quickstart`). Copy the value shown once.

   ```sh
   TOKEN=...   # value shown once
   curl -sS -X POST "$J/agent-pools/demo/enroll" \
     -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
     -d '{"name":"qs-1","os":"linux","arch":"amd64","labels":["cuda12"]}' | tee enroll.json
   ```

   Expected: `200` with `name`, `secret`, `url`, `webSocket: true`, `workDir`. Agent `qs-1` appears under Nodes and in the pool's Agents tab with labels `linux docker amd64` (`cuda12` left off; Activity says so).
3. Start the agent:

   ```sh
   curl -sSO "$J/jnlpJars/agent.jar"
   jq -r .secret enroll.json > secret && chmod 600 secret
   java -jar agent.jar -url "$(jq -r .url enroll.json)" -name "$(jq -r .name enroll.json)" \
     -secret @secret -webSocket -workDir /tmp/qs-agent
   ```

   Expected: agent online. A job restricted to `docker` runs on it; a job with no label does not.
4. Repeat the `curl` with the same token → `409 token_exhausted`. With a made-up token, with a valid token against `/agent-pools/other/enroll`, and against a pool that does not exist → byte-identical `401` bodies.

## Scenario 2 — delegation and visibility (US1, US4, US8)

- As `maya`: change labels and retention in Settings → saved. Ceiling and maintainers are read-only; a hand-made `POST` to `configSubmit` changing `agentCeiling` → `403`, nothing changed.
- As `rob`: Agent Pools list, Overview, Agents, Bootstrap and Activity load; Bootstrap shows `<ENROLLMENT_TOKEN>`; Tokens and Settings → `403`.

  ```sh
  curl -sS -u rob:API_TOKEN "$J/agent-pools/demo/api/json?depth=3" | grep -c "$DEFAULT_TOKEN"   # expect 0
  ```

- As `maya`: the Bootstrap tab snippets contain the controller URL, `demo` and the default token; each has a Copy action.

## Scenario 3 — names and identity (US6)

- Create a permanent agent `manual-1` by hand. Enroll with `{"name":"manual-1"}` → `409 name_conflict`; the response has no `secret`; `manual-1` is unchanged.
- Stop the `qs-1` agent, enroll again with `{"name":"qs-1"}` and a fresh token → `200`, same `secret` as before, still one `qs-1`.
- Enroll with `{"name":"docker"}` (a pool label) → `400 invalid_name`.

## Scenario 4 — labels (US5)

- As `maya`, set *Accepted reported labels* to `cuda*`. Enroll reporting `["cuda12","release-signing"]` → labels include `cuda12`, not `release-signing`; Activity lists the label left off.
- As `admin`, add `release-signing` to *Protected labels*. As `maya`, try to add `release-signing` to the pool's labels → refused with an explanation.

## Scenario 5 — admission hook (US7)

Run a throw-away hook on another host or container reachable from the controller (not on the controller itself) that answers `{"allow":true,"labels":["cuda99"]}`.

- Configure it in Settings; **Test hook** shows status, headers and the body start.
- Enroll → agent carries `cuda99` (accepted by `cuda*`).
- Change the hook to answer `{"allow":false,"reason":"not in inventory"}` → `403 hook_refused` with that reason; no agent created.
- Set the hook URL to `http://127.0.0.1:8080/`, `http://localhost:8080/jenkins/`, `http://169.254.169.254/latest/meta-data/` → each is refused on save with the reason, and Test hook sends nothing.
- Make the hook answer `302` to another host → enrollment gets `503 hook_unavailable` (pool set to *refuse*); nothing is sent to the other host.

## Scenario 6 — clean-up and CLI (US9, US10)

- Set retention to 1 minute, stop an agent → removed after about a minute; Activity records it. Mark another *Keep* → it stays.

  ```sh
  CLI="java -jar jenkins-cli.jar -s $J -auth maya:API_TOKEN"
  $CLI list-agent-pools
  $CLI create-enrollment-token demo --uses 2 --ttl 7d --note asg      # prints value once
  $CLI create-enrollment-token demo --ttl 0                           # fails: must expire within 7 days
  $CLI revoke-enrollment-token demo <first-6-chars>
  $CLI remove-pool-agent demo manual-1                                # fails; manual-1 untouched
  ```

## Security checks (automated in `test/`, listed here for reviewers)

| Check | Spec |
|-------|------|
| 50 simultaneous requests with a single-use token → exactly 1 success | US2-7, SC-005 |
| ceiling 40, 39 present, 20 simultaneous → exactly 1 success | US2-8, SC-005 |
| invalid-token request answered promptly while hook calls are in flight; no hook call made for it | SC-004, FR-019 |
| name of a non-pool agent → 409, node XML unchanged, no secret | US6-2, SC-009 |
| secret obtained in pool A for name X does not connect after X is removed and re-created by hand or enrolled in pool B | research R6 |
| `POST config.xml` / `update-node` on a node cannot add or change pool membership | FR-026 |
| reader: no token value in any page, `api/json`, `api/xml` (`depth`, `tree`, `xpath`) or CLI output | SC-010 |
| maintainer of A gets 403 on every action of B; agent actions on non-members refused | US1-4, US9-5 |
| `GET` on every action path changes nothing; `POST` without crumb refused (except enroll) | FR-048 |
| hook to loopback / link-local / metadata / controller address — directly, via a name, via redirect, via a name whose address changes between calls — delivers no request | US7-6, SC-011 |
| script/markup in name, hostname, labels, facts, hook reason is rendered as text | FR-035 |
| feature switched off (`-Djenkins.agents.pools.AgentPools.disabled=true`): pages, links, commands and endpoint gone; existing pool agents still connect | FR-055 |

## Load check (SC-002, SC-003, SC-004)

On the 8-vCPU reference controller: 300 concurrent enrollments into one pool with ceiling ≥ 300, without a hook (expect all enrolled within 60 s, p95 < 500 ms), then with a hook that sleeps 9 s while sending invalid-token requests (expect those < 500 ms). This run also validates the hook concurrency cap and container thread sizing flagged in research R10.
