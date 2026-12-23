# Quickstart: Validate Agent Pools and Self-Enrollment

This guide validates the feature after implementation. It assumes a JDK supported by this Jenkins checkout, Maven, and a local Jenkins build. For the HTTP enrollment step, use an isolated test controller and a disposable agent host/container; do not use a production token in a shell transcript.

## Build and run focused tests

From the repository root, run the core model/token tests and the Jenkins integration tests added for this feature:

```bash
mvn -pl core -Dtest=AgentPoolStoreTest,AgentPoolTokenTest test
mvn -pl test -am -Dtest=AgentPoolEnrollmentTest -Dsurefire.failIfNoSpecifiedTests=false test
```

Expected: both commands pass. The tests cover token hashing/one-time display, permission boundaries, capacity/token-use reservation races, name collisions, returning-agent updates, admission allow/refuse/timeout behavior, activity retention, and Keep-aware retention.

## Start a local controller

Build the Jenkins WAR and start it with a disposable home:

```bash
mvn -pl war -am -DskipTests package
export JENKINS_HOME="$(mktemp -d)"
java -jar war/target/jenkins.war --httpPort=8080
```

Complete the setup wizard, sign in as an administrator, configure the Jenkins root URL as `http://localhost:8080/`, and ensure inbound agents are enabled. Then create a pool named `team-ci` with a ceiling of at least two, labels such as `linux team-ci`, one default executor, a 10-minute offline retention period, and a maintainer user.

Expected: the pool appears in Agent Pools; its overview shows zero agents and the configured capacity. A user with Overall/Read can inspect the overview and bootstrap page but cannot open token details or change settings. On Bootstrap, the maintainer sees the current default token in generated examples; a read-only user sees a placeholder.

## Create and use a token

As the pool maintainer, create a one-use token from the Tokens page. Copy the token from the one-time result and store it in a local environment variable for this isolated validation session:

```bash
read -rsp 'Enrollment token: ' AGENT_POOL_TOKEN
export AGENT_POOL_TOKEN
printf '\n'
```

Submit a machine enrollment request to the configured local controller:

```bash
curl --fail-with-body --silent --show-error \
  -X POST \
  -H "Authorization: Bearer ${AGENT_POOL_TOKEN}" \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json' \
  --data '{"hostname":"pool-agent-1","operatingSystem":"linux","architecture":"amd64","labels":["validation"]}' \
  http://localhost:8080/agent-pool-enroll/team-ci
```

Expected: the response contains the resolved agent name, configured controller URL, inbound connection secret, work directory, and `reused: false`. The Agents and Activity pages show the new agent/enrollment; the token use count is one and its later listing shows only its prefix. Use the returned details with the standard Jenkins inbound agent launcher, or run the generated cloud-init/systemd example on a disposable Linux host.

## Verify scheduling and refusal behavior

1. Wait for `pool-agent-1` to connect. Create one job with label expression `team-ci && validation` and one job with no label expression.
2. Run the labeled job and verify it can execute on the pool agent. Verify the unlabeled job is not assigned to the exclusive pool agent.
3. Submit a second request with the exhausted one-use token and verify the response is `401` with code `token_exhausted`, with no second agent or successful-use event.
4. Revoke a fresh token and verify a later enrollment returns `token_revoked`; the existing agent remains connected.
5. Set a temporary admission check that refuses with a reason and verify `admission_refused` plus an activity record. Set it unreachable and verify the default refuse policy and configured timeout; switch to allow only for an isolated validation and verify fail-open behavior.
6. Enroll the same resolved name again using a valid token and verify the existing agent is updated in place and its workspace/build history remains associated with the same name. Confirm an occupied non-pool node name is refused.
7. Mark an agent Keep, take it offline, and advance or control the retention clock in the integration test; verify it remains. Clear Keep and verify it is removed after the configured interval.
8. Open `/agent-pools/api/json` and `/agent-pools/team-ci/api/json`, then their `/api/xml` equivalents, with both a reader and maintainer account. Confirm the permitted fields match [pool-cli-and-api.md](contracts/pool-cli-and-api.md) and no response includes a token secret or digest.
9. Run the four documented CLI operations as their authorized users. Confirm unauthorized calls fail and token creation prints the plaintext once.

Expected: agent creation, scheduling, quotas, admission, audit, retention, permission checks, JSON/XML projections, and CLI operations match the [HTTP contract](contracts/enrollment-http.md), [management contract](contracts/pool-cli-and-api.md), and [data model](data-model.md).
