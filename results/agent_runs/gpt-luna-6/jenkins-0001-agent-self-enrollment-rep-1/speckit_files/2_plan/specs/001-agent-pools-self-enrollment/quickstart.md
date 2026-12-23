# Agent Pools Validation Quickstart

Use this guide after the Agent Pools implementation is available in a Jenkins checkout. It validates model rules, the enrollment flow, native agent execution, permission boundaries, management interfaces, admission decisions, and retention behavior.

## Prerequisites

- A JDK and Maven version supported by the checked-out Jenkins revision.
- A Jenkins development controller started from this checkout, with its root URL configured (including any context path).
- An administrator account, a pool maintainer account, and a read-only account for authorization checks.
- `curl` and `jq` for the Linux/macOS HTTP examples. Use PowerShell's `Invoke-RestMethod` and `ConvertFrom-Json` equivalents on Windows.
- A Jenkins inbound agent runtime (`agent.jar`) and a machine able to reach the controller URL.

## 1. Run targeted automated coverage

From the repository root, run the matching unit tests and controller integration tests:

```bash
mvn -pl core -am -Dtest='*AgentPool*Test' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -pl test -am -Dtest='*AgentPool*Test' -Dsurefire.failIfNoSpecifiedTests=false test
```

Expected results include passing coverage for token hashing and one-time disclosure, name normalization and conflict protection, atomic token/capacity reservations, label merging, admission timeout/failure behavior, permissions, JSON/XML output, CLI operations, token rotation, and offline retention.

## 2. Create a pool and enroll an agent

1. As an administrator, create a pool with a label such as `team-linux`, a capacity of at least one, and a maintainer account.
2. As that maintainer, create a short-lived enrollment token with a note and use limit. Copy its full value once and store it in the environment without printing it:

   ```bash
   export JENKINS_URL='https://jenkins.example/ci'
   export POOL_ID='linux-builders'
   read -rsp 'Enrollment token: ' ENROLL_TOKEN; export ENROLL_TOKEN; echo
   ```

3. Submit a report and capture the response without printing connection secrets:

   ```bash
   RESPONSE="$(curl --fail-with-body --silent --show-error \
     -H "Authorization: Bearer ${ENROLL_TOKEN}" \
     -H 'Content-Type: application/json' \
     --data '{"hostname":"agent-01","operatingSystem":"linux","architecture":"amd64","javaVersion":"21","labels":["docker"],"facts":{"image":"builder-test"}}' \
     "${JENKINS_URL}/agent-pools/${POOL_ID}/enroll")"
   AGENT_NAME="$(jq -r .name <<<"${RESPONSE}")"
   AGENT_SECRET="$(jq -r .agentSecret <<<"${RESPONSE}")"
   CONTROLLER_URL="$(jq -r .controllerUrl <<<"${RESPONSE}")"
   ```

4. Start the Jenkins inbound agent with the returned values:

   ```bash
   java -jar agent.jar -url "${CONTROLLER_URL}" -secret "${AGENT_SECRET}" -name "${AGENT_NAME}" -webSocket
   ```

Expected result: the pool agent becomes online and is an ordinary Jenkins agent. Its labels include pool labels, reported labels, operating system, architecture, and approved admission labels. A job with a matching label expression can run on it; an unlabelled job cannot.

## 3. Check rejection paths and concurrent limits

Try an unknown, expired, or revoked token and confirm the response distinguishes `UNKNOWN_TOKEN`, `TOKEN_EXPIRED`, and `TOKEN_REVOKED` with HTTP 401. Exhaust the token use limit and the pool ceiling separately; each should return its own HTTP 409 code. Submit a name that normalizes to an existing manually managed node and confirm HTTP 409 `NODE_NAME_CONFLICT` without a change to that node.

To exercise concurrent reservations in a disposable pool with a low use limit and ceiling, issue more requests in parallel than the available slots. For example, after preparing a JSON request body at `request.json`:

```bash
seq 1 20 | xargs -P20 -I{} curl --silent --show-error \
  -H "Authorization: Bearer ${ENROLL_TOKEN}" \
  -H 'Content-Type: application/json' \
  --data-binary @request.json \
  -o "response-{}.json" -w '%{http_code}\n' \
  "${JENKINS_URL}/agent-pools/${POOL_ID}/enroll"
```

Expected result: the number of successful enrollments never exceeds either the remaining token uses or pool capacity. Repeat with an intentionally slow admission endpoint while another token and pool slot remain available; the unrelated eligible request should complete without waiting for the slow request's lock.

## 4. Validate admission behavior and activity

Configure an admission endpoint that can allow, refuse, delay beyond ten seconds, return malformed JSON, and return a redirect. Use Test Hook to inspect its status, safe headers, and body preview without creating an agent.

Expected results: approved labels are applied; explicit refusals return `ADMISSION_REFUSED`; timeout, malformed response, and redirect outcomes follow the pool's configured failure choice and create activity records. Redirects are not followed. Unsuccessful or unparseable response previews are no longer than 2 KiB. The Activity view identifies the result and relevant token metadata without revealing the bearer token or shared secret.

## 5. Check permissions, data API, and CLI

- As the read-only user, open the pool overview and request `/agent-pools/${POOL_ID}/api/json` and `/api/xml`. Confirm the overview is visible and token values, token digests, and shared secrets are absent.
- As an unrelated user, try to change settings, create/revoke a token, or remove an agent. Confirm each action is denied.
- As the maintainer, run the pool CLI commands over authenticated Jenkins CLI transport:

  ```bash
  java -jar jenkins-cli.jar -s "${JENKINS_URL}" -auth "${JENKINS_USER}:${JENKINS_API_TOKEN}" agent-pool-list
  java -jar jenkins-cli.jar -s "${JENKINS_URL}" -auth "${JENKINS_USER}:${JENKINS_API_TOKEN}" agent-pool-token-create "${POOL_ID}" --note quickstart --uses 1 --lifetime 24h
  ```

- Request `/agent-pools/api/metrics` in JSON and XML. Confirm the enrollment/refusal windows, admission latency, current agent counts, and enrollment-to-first-build measures are returned to callers authorized to see the corresponding pools.

## 6. Verify refresh, move, rotation, and retention

Re-enroll the same pool agent name with changed facts and labels. Confirm the Jenkins node identity, workspace, and build history remain, while reported labels/facts refresh and stale reported labels disappear. Re-enroll with a different pool's token and verify both pools record the move. Revoke a token and confirm existing agents remain connected while new requests fail. With a shortened test interval and retention duration, verify default-token rotation keeps the previous token valid through its own expiry, offline agents are removed after retention, and Keep agents remain.
