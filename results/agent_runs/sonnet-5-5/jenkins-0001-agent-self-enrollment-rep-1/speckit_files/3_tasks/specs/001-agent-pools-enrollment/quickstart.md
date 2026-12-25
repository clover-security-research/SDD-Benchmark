# Quickstart: validating Agent Pools & Self-Enrollment

Run from the repository root. Details are in [contracts/](contracts/) and [data-model.md](data-model.md).

## Prerequisites
- JDK 17+ and Maven (the repository wrapper settings apply). `mvn -v` works.
- The Jenkins root URL is set (Manage Jenkins → System), for example `http://localhost:8080/`.

## 1. Build and run automated tests
```bash
mvn -pl core -am -DskipTests install               # compile core
mvn -pl core test -Dtest='jenkins.agentpools.*Test'   # unit tests
mvn -pl test test -Dtest='jenkins.agentpools.*Test'   # JenkinsRule integration tests
```
Expected: all pass. They cover each user story (US1 to US10), the 300-way concurrency test (SC-002) and the SSRF cases.

## 2. Run a dev controller
```bash
mvn -pl war -am -Pquick-build jetty:run   # or: mvn -pl war jetty:run after install
```
Open `http://localhost:8080/manage/agent-pools/`. Expected: an empty list.

## 3. Create a pool and enroll a machine (US1, US2, US3)
1. As administrator: create the pool `linux-ci` with labels `linux-ci`, ceiling 5, and yourself as maintainer.
2. In **Tokens**, create a single-use token (24 h). Copy the value shown once.
3. Enroll:
   ```bash
   curl -sS -X POST http://localhost:8080/agent-pools-enroll/linux-ci/enroll \
     -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
     -d '{"hostname":"demo-1","os":"linux","arch":"x86_64","labels":"docker"}'
   ```
   Expected: 200 with `name`, `secret`, `url`, `webSocket: true`, `workDir`.
4. Start the agent with the returned values (`java -jar agent.jar -url … -webSocket -name demo-1 -secret … -workDir …`). `demo-1` appears online under Nodes with labels `linux-ci docker linux x86_64`.
5. Repeat the curl with the same token. Expected: 409 `token_exhausted`. With a bad token: 401.
6. Run a Freestyle job with label expression `docker`. Expected: it runs on `demo-1`. A job with no label never does.

## 4. Spot-check the other stories
- **Maintainer rights (US2)**: sign in as a non-admin maintainer. Token and agent actions work. Create pool, ceiling and maintainers are refused.
- **Bootstrap (US4)**: the snippets contain the pool and the default token. A Read-only user sees `<TOKEN>`.
- **Returning machine (US5)**: enroll `demo-1` again with different labels. There is one node with refreshed labels. Enrolling as `built-in` or a manual agent gives 409.
- **Reserved labels (US6)**: as admin, reserve `release-signing`. Report it in an enrollment. It is not applied, and Activity records it.
- **Hook (US7)**: point the pool at a local test service on a non-loopback address. `allow:false` gives 403. A `http://127.0.0.1/` hook is blocked unless allowed.
- **CLI (US10)**: `java -jar jenkins-cli.jar -s … create-enrollment-token linux-ci --ttl 7d --uses 3 --note ci`. `--ttl 0` is rejected.
- **Retention (US9)**: stop the agent. It is removed after the retention time. With *Keep* it stays.
- **Disabled flag (US8.3)**: start with `-Djenkins.agentpools.enabled=false`. The page, CLI commands and endpoint (404) are absent.

## 5. Load check (SC-002, SC-003)
Fire 300 parallel enrollments (`xargs -P 300` over the curl above, with a multi-use token and ceiling 300). Expected: all succeed within 60 s, the agent count is at most the ceiling, and uses are at most the token maximum. Repeat with ceiling 100: exactly 100 succeed and the rest get 409.
