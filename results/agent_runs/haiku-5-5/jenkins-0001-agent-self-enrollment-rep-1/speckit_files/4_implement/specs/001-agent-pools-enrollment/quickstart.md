# Quickstart: Validate Agent Pools & Self-Enrollment

**Feature**: `001-agent-pools-enrollment` | **Contracts**: [enrollment-endpoint](contracts/enrollment-endpoint.md), [admission-hook](contracts/admission-hook.md), [cli-and-data-interface](contracts/cli-and-data-interface.md)

This guide runs the feature end to end on a local controller. It describes the checks, not the implementation; implementation tasks belong in `tasks.md`.

## Prerequisites

- JDK and Maven as required by the repository's `pom.xml` (see [CONTRIBUTING.md](../../../CONTRIBUTING.md)).
- A clean checkout of this branch with the feature built.
- Two shells: one for the controller, one for the simulated machine.
- A test admission hook (optional, needed for scenario 6). The example in [admission-hook.md](contracts/admission-hook.md) runs on `127.0.0.1:8099`.

## Setup

```sh
# Build the core and the war (CONTRIBUTING.md)
mvn -am -pl war,bom -Pquick-build clean install

# Start a local controller (CONTRIBUTING.md)
mvn -pl war hpi:run
```

Open the controller, create an administrator account, and note the root URL. It is used as `JENKINS_URL` below.

```sh
export JENKINS_URL=http://localhost:8080/jenkins/
```

## Scenario 1: Create a pool as administrator

1. Open **Manage Jenkins → Agent Pools** (or `$JENKINS_URL/agent-pools/`).
2. Create pool `linux-ci` with labels `linux docker`, ceiling `30`, executors `1`, retention `10`.
3. Confirm the Overview tab shows labels `linux docker`, `0/30` online and an empty 24-hour utilisation.

Expected: the pool appears in the list; the default token exists in the Tokens tab with its first 6 characters shown.

## Scenario 2: Machine self-enrolls with the default token (US1)

Get the default token from the Bootstrap tab (copy the cloud-init snippet) or from the CLI.

```sh
export POOL_TOKEN='<paste token>'
cat > enroll.json <<'EOF'
{ "hostname": "vm-01", "os": "linux", "arch": "amd64", "javaVersion": "21.0.4",
  "labels": ["cuda12"], "facts": { "image": "ubuntu-24.04-ci-2026-12" } }
EOF

curl --fail-with-body -sS -H "Authorization: Bearer $POOL_TOKEN" \
  -H "Content-Type: application/json" --data-binary @enroll.json \
  "$JENKINS_URL/agent-enroll/linux-ci"
```

Expected:
- HTTP 200 with `agentName` `vm-01`, a `secret`, `webSocket: true`, `outcome: CREATED`.
- The Agents tab lists `vm-01` with labels `linux`, `docker`, `cuda12`, `linux` OS label and `amd64` architecture label (FR-027).
- Starting the standard agent with the returned values brings `vm-01` online within 60 seconds (SC-001).

## Scenario 3: Label expressions route jobs (US3)

1. Create a Freestyle job restricted to `linux && cuda12`. Run it.
2. Create a second job with no label expression. Confirm it never runs on `vm-01` (FR-004).

Expected: the first build runs on `vm-01`; the second does not.

## Scenario 4: Returning machine keeps its identity (US4)

```sh
# Same hostname, different reported labels
cat > enroll2.json <<'EOF'
{ "hostname": "vm-01", "labels": ["cuda13"] }
EOF
curl --fail-with-body -sS -H "Authorization: Bearer $POOL_TOKEN" \
  -H "Content-Type: application/json" --data-binary @enroll2.json \
  "$JENKINS_URL/agent-enroll/linux-ci"
```

Expected: `outcome: RETURNED`; one `vm-01` agent with its build history; `cuda12` removed from its labels and `cuda13` added. The default token's use count did not change (A-6).

## Scenario 5: Refusals (FR-018, FR-024, FR-030)

| Attempt | Expected HTTP | `error` |
|---|---|---|
| Token value with one character changed | 401 | `unauthorized` |
| Token revoked (Tokens tab → Revoke), then enroll | 401 | `unauthorized` |
| Enroll with name of a hand-made node (create one first) | 409 | `conflict` (no secret returned) |
| Enroll `vm-01` from a second machine while `vm-01` is online | 409 | `conflict` |
| Label `bad label` (contains a space) | 400 | `invalid_request` |
| Request with no `Authorization` header | 401 | `unauthorized` |

Each refusal appears in the Activity tab with its reason and no token value (FR-045, FR-046).

## Scenario 6: Admission hook (US5)

1. Start the example hook on `127.0.0.1:8099`.
2. In the pool's Settings tab, set the hook URL to `http://127.0.0.1:8099/`, add a shared secret, and save. Confirm the secret field is blank after saving (FR-032).
3. Click **Test hook**. Expected: the status code, headers and body are shown; no agent is created and the token's use count is unchanged (FR-037).
4. Enroll `allowed-01` (accepted, with `rack-b4` label) and `other-02` (HTTP 403 with the reason).
5. Stop the hook and enroll again. Expected with the default setting: HTTP 503 `service_unavailable`. After setting "allow when unreachable": HTTP 200 without `rack-b4`.

## Scenario 7: Team ownership without administrator rights (US2)

1. As administrator, create user `maintainer-a` and add them as a maintainer of `linux-ci`.
2. Log in as `maintainer-a`. Create a token, change the labels, and revoke the token.
3. Try to change the ceiling or the maintainer list. Expected: refused.
4. Try to create a token for a pool where this user is not a maintainer. Expected: refused.

## Scenario 8: Command line and data interface (US8)

```sh
# Create a single-use, 1-hour token (prints the value once)
java -jar jenkins-cli.jar -s "$JENKINS_URL" create-agent-pool-token linux-ci --uses 1 --ttl 1h --note "one-off"

# Read the pool with depth 1
curl -sS -u "$USER_ID:$API_TOKEN" "$JENKINS_URL/agent-pools/linux-ci/api/json?depth=1"
```

Expected: the token appears in the Tokens tab; the data response contains agents, tokens, bootstrap and activity; no token value or secret appears in the response (SC-008).

## Scenario 9: Feature switch (FR-054)

Start the controller with `-Djenkins.agentpools.enabled=false`. Then:

- `GET $JENKINS_URL/agent-pools/` returns 404.
- `POST $JENKINS_URL/agent-enroll/linux-ci` returns 404.
- No pool agents are created.

## Tests

Run the feature's automated checks. Test classes are added under the locations in plan.md.

```sh
mvn spotless:apply                          # formatting (CONTRIBUTING.md)
mvn -pl core test -Dtest='jenkins.agentpools.**'
mvn -pl test -Dtest='jenkins.agentpools.**' test
```

The integration tests cover concurrent enrollment (SC-003, SC-007), the non-pool node rule (SC-008), and retention (FR-040).
