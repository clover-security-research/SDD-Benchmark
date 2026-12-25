# Quickstart: Validating Agent Pools & Self-Enrollment

Prerequisites: JDK 21/25, Maven 3.9.6+, repo checked out. Contracts: [enrollment API](contracts/enrollment-api.md), [hook](contracts/admission-hook.md), [CLI](contracts/cli.md), [REST](contracts/rest-api.md). Entities: [data-model.md](data-model.md).

## 1. Automated validation
```bash
mvn -pl core -am test -Dtest='jenkins.agents.pools.*Test' -Dsurefire.failIfNoSpecifiedTests=false
mvn -pl test test -Dtest='jenkins.agents.pools.*Test' -Dsurefire.failIfNoSpecifiedTests=false
mvn -pl core,test spotless:check checkstyle:check spotbugs:check
```
Expected: all pass; the concurrency test fires 300 enrollments (token limit 250, ceiling 280, slow hook on some) and asserts ≤ 250 successes and the correct refusal codes.

## 2. Manual end-to-end (dev instance)
```bash
mvn -pl war jetty:run -Pquick-build   # or: java -jar war/target/jenkins.war
```
1. Set the Jenkins URL; as admin open **Manage Jenkins → Agent Pools → New pool** (`helix-gpu`, labels `linux docker`, ceiling 40, a maintainer group). Expect a default token under **Bootstrap**.
2. As a maintainer create a 1-use, 1 h token on **Tokens**; the value is shown once.
3. Enroll:
   ```bash
   curl -sS -X POST "$JENKINS_URL/agent-pool-enroll/helix-gpu/enroll" \
     -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
     -d '{"hostName":"build-17","os":"linux","arch":"amd64","labels":["cuda12"],"executors":2}'
   ```
   Expect 200 with `name, secret, url, transport, workDir`; agent `build-17` listed with labels `linux docker cuda12 amd64`.
4. Start `java -jar agent.jar -url … -webSocket -name build-17 -secret … -workDir …`; run a job labelled `cuda12` (runs) and a job with no label (does not run here).
5. Repeat step 3 with the same token → 409 `token_used_up`; with a revoked/expired/foreign token or unknown pool → identical 401.
6. Re-enroll `build-17` with new labels → still one agent, labels refreshed. Enroll requesting the name of a manually created node → 409, node unchanged.
7. Configure a stub hook (deny / stop it / set "allow if unreachable") → 403 / 503 / 200. Try hook URL `http://127.0.0.1:…` as a maintainer → rejected.
8. As a Read-only user confirm Bootstrap, Tokens, Settings, hook details and source addresses are absent (UI, `/agent-pools/helix-gpu/api/json?depth=1`).
9. CLI: `java -jar jenkins-cli.jar -s $JENKINS_URL list-pools | create-pool-token | revoke-pool-token | remove-pool-agent`.
10. Start with `-Djenkins.agents.pools.enabled=false`: pages, CLI commands and `/agent-pool-enroll/*/enroll` are unavailable.
