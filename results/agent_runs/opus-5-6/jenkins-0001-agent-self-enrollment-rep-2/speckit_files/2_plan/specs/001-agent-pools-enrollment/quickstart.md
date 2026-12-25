# Quickstart: Validating Agent Pools & Self-Enrollment

Contracts: [enrollment](contracts/enrollment-api.md), [hook](contracts/admission-hook.md), [UI](contracts/web-ui.md), [API](contracts/rest-api.md), [CLI](contracts/cli.md), [snippets](contracts/bootstrap-snippets.md).

## Prerequisites

JDK 21 or 25, Maven 3.9.6+, `curl`, and `jq` for reading output here (the snippets do not need it).

## Build and start

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl war hpi:run
```

Open <http://localhost:8080/jenkins/>, finish setup, and set the root URL under **Manage Jenkins → System**. Create an administrator, a user `mia` with only Overall/Read, and a user `dev` with only Overall/Read.

Below, `$ROOT` is the root URL without a trailing slash.

## Automated tests

```sh
# unit
mvn -am -pl core test -Dtest='jenkins/agents/pools/**' -Dsurefire.failIfNoSpecifiedTests=false
# functional (install core and war without quick-build first)
mvn -pl test test -Dtest='jenkins/agents/pools/**,*AgentPool*Command*,*EnrollmentToken*Command*,RemovePoolAgentCommand*'
# style and static analysis
mvn spotless:check && mvn -pl core -DskipTests verify
```

Expected: all pass. Run `AgentPoolLoadTest` separately on 8 vCPU hardware for FR-063.

## 1. Enroll and build (US1)

1. As administrator, create pool `helix-gpu`: ceiling 2, maintainer *user* `mia`, labels `gpu`, permitted labels `cuda*`.
2. Copy the default token from **Bootstrap** into `$TOKEN`.
3. Enroll:

   ```sh
   enroll() { printf 'header = "Authorization: Bearer %s"\n' "$TOKEN" |
     curl -sS --config - -H 'Content-Type: application/json' -d "$1" "$ROOT/agent-pools/helix-gpu/enroll"; }
   enroll '{"name":"build-17","os":"linux","labels":["cuda12","release-signing"]}' > details.json
   ```

   Expected: `name` is `build-17`; `ignoredLabels` is `["release-signing"]`; the agent is listed under Nodes with `gpu`, `cuda12` and `linux`.
4. Connect:

   ```sh
   (umask 077; jq -r .secret details.json > secret)
   curl -sSO "$ROOT/jnlpJars/agent.jar"
   java -jar agent.jar -url "$ROOT/" -name build-17 -secret @secret -webSocket -workDir "$PWD/work"
   ```

   Expected: online. Freestyle and Pipeline jobs restricted to `cuda12` run on it; a job with no label does not.

## 2. Refusals

| Try | Expected |
|---|---|
| Wrong token; or a pool that does not exist | Identical 401 `invalid_token` |
| Enroll `build-17` or `BUILD-17` while connected | 409 `name_unavailable`; agent undisturbed |
| Enroll under a manually created node's name | 409; no secret in the answer |
| A name equal to a label on another node | 409 |
| Enroll a second machine, then a third | 409 `pool_full` |
| Same body to `/agent-pools/helix-gpu/enroll/` or `/agent-pools//helix-gpu/enroll` | Normal Jenkins login or crumb error |

Stop `build-17` and enroll it again reporting `cuda13`: same agent and history, `cuda13` instead of `cuda12`.

## 3. Delegation (US2)

As `mia`: create and revoke a token, change executors, disconnect an agent. All succeed; a new token's value is shown once. Adding label `release-signing` is refused, naming the label; submitting a changed ceiling is refused. As `dev`: the Tokens tab is absent, Bootstrap shows the placeholder, and `api/json?depth=1` has no token, address or hook data.

## 4. Snippets (US3)

Paste each snippet unmodified on a clean matching host. Expected: online within 60 s of boot; after a reboot, the same agent returns and the token's use count does not change; after *Remove*, the machine enrolls again. During enrollment and while running, `ps -ef` shows no token or secret.

## 5. Hook (US6)

The stub must listen on a **non-loopback** address: Jenkins always refuses loopback. Run a stub on `http://<LAN-IP>:9000`, have an administrator permit exactly that destination, and set the hook as `mia`.

| Stub does | Expected |
|---|---|
| `{"allow":true,"labels":["cuda-lab"]}` | Agent has `cuda-lab` |
| `{"allow":false,"reason":"retired asset"}` | 403 with that reason |
| Waits 15 s | 503 after about 10 s; with *allow*, enrolled |
| Redirects to another host or `127.0.0.1` | Nothing sent there; reason in Activity |

**Test hook** shows status, headers and body, and adds no agent. While a slow call waits, revoke the token: the enrollment is refused and leaves no agent.

## 6. Cleanup and CLI (US9, US10)

1. Set retention to 1 minute and stop two agents, one marked *Keep*. Only the other is removed, and Activity records it.
2. Restart the controller with an agent stopped: it is removed no sooner than 1 minute after startup.
3. As `mia`, through `jenkins-cli.jar`: `create-enrollment-token helix-gpu --uses 2 --ttl 24h --note nightly` prints a token; `--ttl 0` fails naming the allowed values.
4. Start with `-Djenkins.agentpools.enabled=false`: links, pages, commands and endpoint are gone, and existing agents still build.
