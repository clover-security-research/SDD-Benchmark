# Quickstart: validating Agent Pools & Self-Enrollment

## Prerequisites
- Java and Maven per `CONTRIBUTING.md`; run from the repository root.
- Jenkins root URL configured when running manually.

## Automated validation
```bash
mvn -pl core test -Dtest='jenkins.agents.pools.*Test'
mvn -pl test test -Dtest='jenkins.agents.pools.*Test'
```
Expected: unit tests (label policy, token rules, SSRF guard, name normalization) and `JenkinsRule` tests (enrollment, permissions, CLI, hook, 2x race, restart durability) pass.

## Manual end-to-end
1. Start the dev controller (`mvn -pl war jetty:run`), sign in as admin, open Manage Jenkins → Agent Pools, create pool `demo` (ceiling 5, labels `gpu`).
2. Enroll with the default token (Bootstrap tab):
   ```bash
   curl -s -X POST "$JENKINS/agent-pools/demo/enroll" -H "Authorization: Bearer $TOKEN" \
     -H 'Content-Type: application/json' -d '{"hostname":"h1","os":"linux","arch":"amd64","labels":"docker"}'
   ```
   Expect `200` with `name, secret, url, webSocket, workDir`, and node `h1` under Nodes with labels `gpu docker linux amd64`.
3. Re-run with the same hostname: same node, no new slot. Use a bad token: `401`. Use a single-use token twice: second gets `409`.
4. As a group-member maintainer (Overall/Read only): manage tokens and agents; confirm the ceiling, maintainers and delete are unavailable.
5. As a Read-only user: confirm Tokens, Bootstrap, Activity and `api/json?depth=1` omit protected sections.
6. Set `-Djenkins.agentpools.enabled=false` and confirm the page, CLI and endpoint are gone.

See [contracts/](contracts/) for exact formats and [data-model.md](data-model.md) for fields.
