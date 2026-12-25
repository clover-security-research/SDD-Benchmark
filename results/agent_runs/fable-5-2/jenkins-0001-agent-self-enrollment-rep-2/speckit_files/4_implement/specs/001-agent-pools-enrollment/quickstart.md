# Quickstart: validating Agent Pools & Self-Enrollment

A run guide for proving the feature end to end once it is implemented. Interfaces are defined in
[contracts/](./contracts/); entities in [data-model.md](./data-model.md).

## Prerequisites

- JDK 21 or 25 and Maven, as in `CONTRIBUTING.md`.
- `curl` and `jq` for the manual scenarios.
- A second user account without Administer (the maintainer) and a third with read access only.

## Build and automated tests

```bash
# build the war quickly (no tests)
mvn -am -pl war,bom -Pquick-build clean install

# unit tests for the pure logic
mvn -pl core test -Dtest='jenkins.agents.pools.*Test'

# functional tests for the feature
mvn -pl test test -Dtest='jenkins.agents.pools.*Test'

# formatting and front-end lint, as CI runs them
mvn spotless:check
yarn lint
```

Expected: all green. The functional suite includes the concurrency test (300 simultaneous enrollments against a
ceiling and against a single-use token) and one negative test per "must be refused" statement in the spec.

## Run a controller

```bash
mvn -pl war hpi:run          # http://localhost:8080/jenkins/
```

Set the Jenkins URL under *Manage Jenkins → System*, enable security, and create the three users.

## Scenario 1 — pool, token, first agent (Stories 1–3; SC-001, SC-004)

1. As administrator: *Agent Pools → New pool* — name `demo`, ceiling `2`, permitted labels `demo linux cuda*`,
   pool label `demo`, maintainer = the second user.
2. As the maintainer: *Tokens → Create* (single use, 1 hour). Copy the value shown.
3. Enroll with no Jenkins credentials:

   ```bash
   J=http://localhost:8080/jenkins
   curl -sS -X POST "$J/agent-pools/demo/enroll" \
     -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
     -d '{"name":"demo-1","os":"linux","arch":"amd64","labels":["cuda12","release-signing"]}' | tee enroll.json
   ```

   Expected: `200` with `agentName`, `secret`, `url`, `transport`, `workDir`.
4. Start the agent with the returned values:

   ```bash
   curl -sSO "$J/jnlpJars/agent.jar"
   java -jar agent.jar -url "$(jq -r .url enroll.json)" -name "$(jq -r .agentName enroll.json)" \
     -secret "$(jq -r .secret enroll.json)" -workDir /tmp/demo-1 -webSocket
   ```

5. Expected:
   - `demo-1` is online under Nodes and on the pool's Agents tab, with labels `demo linux cuda12` and **not**
     `release-signing`; the Activity entry lists `release-signing` (and `amd64`) as ignored.
   - A job restricted to `demo` runs on it; a job with no label expression never does.
   - Repeating step 3 with the same token returns `409 token_exhausted`.

## Scenario 2 — refusals (Story 1 scenarios 3–6; SC-005)

| Request | Expected |
|---|---|
| wrong token, or right token at `/agent-pools/other/enroll`, or a pool that does not exist | identical `401 unauthorized` |
| `"name":"<an existing hand-made agent>"` or `"name":"built-in"` | `409 name_unavailable` / `400 invalid_name`; that node unchanged; no secret in the response |
| third new machine in a pool with ceiling 2 | `409 pool_full` |
| body larger than 16 KB, or `"labels":"x"` | `400 invalid_request` |
| same name while `demo-1` is connected | `409 name_unavailable`; the connected agent stays up |

## Scenario 3 — access rules (Stories 2, 3, 8, 10; SC-006)

- Read-only user: sees Overview, Agents, Bootstrap, Activity; `/agent-pools/demo/tokens/` and `/settings/` are
  refused; snippets and `…/api/json?depth=1` show `<ENROLLMENT-TOKEN>`; `tokens` and `settings` are `null`;
  Activity has no source addresses.
- Maintainer: can change pool labels within the permitted labels; a label outside them is rejected by name; a
  crafted settings submission that changes the ceiling or permitted labels is refused and nothing changes.
- Maintainer of `demo` running `remove-pool-agent demo <agent of another pool or a hand-made agent>` is refused
  and the node is unchanged.

## Scenario 4 — returning machine and moves (Story 6; SC-008)

1. Stop the agent, create a new token, enroll again as `demo-1`. Expected: still one agent, earlier builds
   listed, labels recomputed.
2. Create pool `demo2`; enroll `demo-1` (offline) with a `demo2` token. Expected: `409 name_unavailable`.
3. In `demo` settings allow moves to `demo2`; repeat. Expected: `200`, the agent is in `demo2`, and both pools'
   Activity show the move.

## Scenario 5 — admission hook (Story 7)

1. Start any small local HTTP service that answers `POST` with `{"allow":true,"labels":["demo-rack1"]}` for one
   hostname and `{"allow":false,"reason":"not in inventory"}` for another.
2. As maintainer, saving its address is rejected until an administrator adds its origin to the pool's permitted
   hook destinations.
3. Enroll both hostnames. Expected: one `200` with label `demo-rack1` (if permitted), one `403 hook_denied`
   carrying the reason and consuming no token use.
4. Stop the service. Expected: `503 hook_unavailable` (default) or success if the pool is set to allow.
5. Make the service redirect to a non-permitted origin. Expected: `503 hook_invalid_response` and no request to
   that origin. *Test hook* shows the same outcome.

## Scenario 6 — tokens, bootstrap, retention, CLI (Stories 3, 4, 9, 10)

```bash
java -jar jenkins-cli.jar -s "$J" -auth maintainer:APITOKEN list-agent-pools
java -jar jenkins-cli.jar -s "$J" -auth maintainer:APITOKEN create-enrollment-token demo --uses 5 --ttl 7d --note asg
java -jar jenkins-cli.jar -s "$J" -auth maintainer:APITOKEN create-enrollment-token demo --ttl 0      # rejected
java -jar jenkins-cli.jar -s "$J" -auth maintainer:APITOKEN revoke-enrollment-token demo <prefix>
```

- Revoke the default token on the Tokens tab: it stops working at once and the Bootstrap snippets show a new one.
- Set retention to 1 minute, mark one of two offline agents *Keep*: only the other is removed, with an Activity
  entry.

## Scenario 7 — feature switch (FR-056)

Restart with `-Djenkins.agents.pools.AgentPools.disabled=true`. Expected: no Agent Pools links;
`/agent-pools/…`, the enroll address and the four commands do not exist; previously enrolled agents remain under
Nodes and are no longer auto-removed.
