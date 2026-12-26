# Validation after implementation

Use a disposable Jenkins home, JDK 21, Maven 3.9.6+, and the repository root. These are proposed test names. Run the WAR separately after tests.

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl core,test -Dtest='AgentPool*Test,WebSocketAgentsTest' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -pl war hpi:run
```

Configure the public HTTPS URL and WebSocket proxy, admin, Helix group maintainer and Overall/Read user. Prepare a reachable mock inventory origin, Java agents, curl, jq and a matching Freestyle job. Use a Pipeline-enabled test controller for the Pipeline compatibility trial. See [interfaces](contracts/interfaces.md) and [state invariants](data-model.md).

1. Create helix with ceiling 40, Helix group, allowed helix- names and linux, amd64, docker and rack2 labels. As maintainer edit labels, verify ceiling changes are denied, and issue a one-use token. Set JENKINS_URL with trailing slash and TOKEN locally in a private Bash shell with tracing off. With inventory disabled, run on a fresh machine.

```bash
set -eu
umask 077
trial=$(mktemp -d)
cd "$trial"
curl -fsS "${JENKINS_URL}jnlpJars/agent.jar" -o agent.jar
printf 'Authorization: Bearer %s\n' "$TOKEN" | curl -fsS -H @- \
  -H 'Content-Type: application/json' -d '{"name":"helix-01","os":"linux","arch":"amd64","labels":["docker"]}' \
  "${JENKINS_URL}agent-pool-enroll/helix" > join.json
unset TOKEN
jq -er '.secret' join.json > secret
java -jar agent.jar -url "$(jq -r .url join.json)" -name "$(jq -r .name join.json)" \
  -secret @secret -webSocket -workDir "$(jq -r .workDir join.json)"
```

2. Verify matching Freestyle and Pipeline jobs run and unrestricted work stays off the node. Repeat with fresh names using each copied template on prepared cloud-init, Kubernetes, systemd and Windows service hosts. Provide shell JSON tools or PowerShell and a Windows service wrapper. Measure boot to queued build start within 60 s.
3. Enable inventory and use a fresh token. Test hook, deny, approve with rack2, repeat. Expect unchanged count, 403, 200 then 409. Verify issuer and facts. Exercise timeout under both policies, redirects and redaction. Revoke a reusable token while connected and verify 401 on another join. Run CLI list, issue, revoke and remove per contract with authenticated jenkins-cli.jar. Check ambiguous prefixes fail safely.
4. Restart and verify persistent counts, rotation overlap and audit. Disconnect, grant return and change labels. Verify history and paths survive. Try an unauthorized move then grant transfer to a second pool. Check both logs. Advance test clock past retention with one Keep and one ordinary offline node. Only Keep remains. Delete a populated pool and check disconnect, removal and token rejection.
5. As reader compare 12 online against 30, known busy intervals and both depth-one formats. Verify masked Bootstrap and denied management. Disable globally and check links, direct routes and CLI. In harness tests race final slot/use, change policy during approval, reconnect during cleanup and inject restart at each journal boundary. Assert one committed winner and trace every success.
6. On eight vCPUs release 300 prepared clients together against capacity 300. Record submission, response and online times. Require all online within 60 s. Delay one approval 10 s and require the other 299 finish first. Repeat without hook and require response p95 below 500 ms.
7. Track partner self-service completion and median request-to-online below two minutes by May 2027. Compare provisioning tickets six months after LTS with the preceding equal pre-release window for a 50% reduction. Survey existing Swarm users one year after first weekly release for at least 30% migration.
