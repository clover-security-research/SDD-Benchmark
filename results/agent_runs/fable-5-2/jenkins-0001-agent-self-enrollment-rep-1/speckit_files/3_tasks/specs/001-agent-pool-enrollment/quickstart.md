# Quickstart: validating Agent Pools & Self-Enrollment

Runnable checks that show the feature working end to end. Contracts: [contracts/](./contracts/);
entities: [data-model.md](./data-model.md).

## Prerequisites

- JDK 21 (or 25), Maven, and the repository's frontend toolchain as described in `CONTRIBUTING.md`.
- `curl` and a second terminal.

## Build and run

```bash
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl war hpi:run            # http://localhost:8080/jenkins/
```

In the running instance: enable security with a user database, create an administrator `admin`, a user
`lead` (no Administer, Overall/Read only) and a user `dev` (Overall/Read only), and set
*Manage Jenkins → System → Jenkins URL*.

```bash
export J=http://localhost:8080/jenkins
```

## Automated checks

```bash
# unit tests of the new package
mvn -pl core test -Dtest='jenkins.agents.pools.*Test'

# integration tests (JenkinsRule)
mvn -pl test test -Dtest='jenkins.agents.pools.*Test'

# formatting and static checks used by the repository
mvn spotless:apply
mvn -pl core,test verify -DskipTests
```

Expected: all green. The integration suite includes the concurrency tests for SC-004 (50 × single-use token;
300 × ceiling 30 with 25 agents) and the access matrix tests for SC-005, SC-008 and SC-009.

## Scenario 1: create and delegate a pool (US1)

1. As `admin`: *Manage Jenkins → Agent Pools → New pool*: name `demo`, labels `linux docker`, ceiling `3`,
   maintainers `lead`.
2. As `lead`: open `demo → Settings`; change retention to `5`; save. **Expected**: saved.
3. As `lead`: the ceiling, maintainers, permitted labels and permitted hook hosts are read-only; adding label
   `release-signing` to the pool labels is refused.
4. As `dev`: `demo` shows Overview, Agents, Bootstrap, Activity only; `…/demo/tokens` and `…/demo/configure`
   answer 403.

## Scenario 2: enroll a machine (US2, US4)

1. As `lead`: `demo → Bootstrap`; copy the token shown in the cloud-init snippet into `$TOKEN`.
2. Enroll:

   ```bash
   curl -sS -X POST "$J/agent-pools/demo/enroll" \
     -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
     -d '{"name":"build-17","os":"linux","arch":"amd64","labels":["docker","release-signing"]}'
   ```

   **Expected**: `200` with `name`, `secret`, `url`, `webSocket: true`, `workDir`
   ([enrollment-api.md](./contracts/enrollment-api.md)). `build-17` is listed under *Nodes* with labels
   `linux docker` (the pool's permitted labels default to the labels given at creation); Activity shows
   the enrollment with `release-signing` and `amd64` recorded as dropped.
3. Start the agent with the returned values:

   ```bash
   curl -sSO "$J/jnlpJars/agent.jar"
   java -jar agent.jar -url "$J/" -name build-17 -secret <secret> -webSocket -workDir /tmp/agent
   ```

   **Expected**: the agent is online. A Freestyle job restricted to `docker` runs on it; a job with no
   label expression does not.

## Scenario 3: refusals (US2, edge cases)

| Request | Expected |
|---|---|
| wrong token, or pool `nope` | `401 invalid_token`, identical body in both cases |
| body `{"executors": 0}` | `400 invalid_request` |
| `{"name":"<an existing manually created agent>"}` | `409 name_unavailable`; that agent's config unchanged |
| a fourth distinct name with ceiling 3 | `409 pool_full` |
| `build-17` again while the pool is full | `200`, same `secret`, still one node |
| as `dev` (logged in), `GET $J/manage/agent-pools/demo/api/json?depth=1` | no token value anywhere; `bootstrap.tokenIncluded` is `false` |
| anonymous without Overall/Read, any pool page or API | `403` |

## Scenario 4: tokens (US3, US10)

```bash
java -jar jenkins-cli.jar -s "$J" -auth lead:<api-token> create-enrollment-token demo --uses 1 --ttl 1h --note "win box"
java -jar jenkins-cli.jar -s "$J" -auth lead:<api-token> create-enrollment-token demo --ttl 0     # refused
```

Use the printed token once (`200`), twice (`409 token_exhausted`). The Tokens tab shows 1/1 and only the
6-character prefix. Revoke it by prefix with `revoke-enrollment-token demo <prefix>`; the next use is `401`.

## Scenario 5: admission hook (US7)

1. Run any local service on `localhost:9000` that answers `{"allow": false, "reason": "unknown host"}`.
2. As `lead`: set the hook URL to `http://localhost:9000/admit`. **Expected**: refused (host not permitted).
3. As `admin`: add `localhost:9000` to the permitted hook hosts. As `lead`: save the hook URL; press
   *Test hook*. **Expected**: status, headers and body shown; no agent created.
4. Enroll. **Expected**: `403 hook_denied` with the reason; token use count unchanged.
5. Stop the service; enroll. **Expected**: `503 hook_unavailable`; with *allow enrollment* selected, `200`.

## Scenario 6: retention and Keep (US9)

Set retention to 1 minute; enroll `a` and `b` without connecting them; mark `b` *Keep*. After about two
minutes `a` is gone and `b` remains; Activity shows the removal by retention.

## Scenario 7: feature switch

Restart with `-Djenkins.agentpools.enabled=false` (`mvn -pl war hpi:run -Djenkins.agentpools.enabled=false`).
**Expected**: no Agent Pools links; `/agent-pools/...` and `/manage/agent-pools/...` answer 404; the pool CLI
commands are unknown; `build-17` is still listed under *Nodes* and can still connect with its secret.
