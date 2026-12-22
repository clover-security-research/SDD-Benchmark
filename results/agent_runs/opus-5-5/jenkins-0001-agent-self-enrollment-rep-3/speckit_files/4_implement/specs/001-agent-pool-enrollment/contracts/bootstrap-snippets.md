# Contract: Bootstrap Snippets

**Requirements**: FR-013, FR-014, US4 · **Implemented by**: `AgentPool/bootstrap.jelly` + `AgentPool/snippets/*.jelly`

## Template variables

| Variable | Source | Shown to readers |
|---|---|---|
| `JENKINS_URL` | `Jenkins.get().getRootUrl()` (configured value only, R-21) | yes |
| `POOL` | pool name | yes |
| `TOKEN` | current default token value | **No.** Readers see the literal `<ENROLLMENT_TOKEN>` |

If the root URL is not configured, the tab shows an error with a link to *Manage Jenkins → System* and renders no snippet.

## Behaviour every snippet must have

1. Send the token only in `Authorization: Bearer …`, never in a URL or on a command line visible in `ps`, where the platform allows. Use a file, an environment file, or a Kubernetes `Secret`.
2. Send a JSON body with `hostname`, `os`, `arch` and `java`. Optionally send `labels` and `facts.image`, using commented placeholders that the operator fills in.
3. Fail the boot step on a non-2xx response, and print the `error` code from the response.
4. Write `secret` to a file readable only by the agent user (mode `0600`, or an ACL-restricted file on Windows).
5. Download `${JENKINS_URL}jnlpJars/agent.jar`.
6. Start `java -jar agent.jar -url "$url" -name "$name" -secret @"$secretFile" -webSocket -workDir "$workDir"`, using the values from the **response**, not the snippet constants.
7. Re-enroll on every boot. The returning-machine rules keep the same node.

## Snippets

| Snippet | Shape | Notes |
|---|---|---|
| **cloud-init** | `#cloud-config` with `packages: [curl, jq, openjdk-21-jre-headless]`, `write_files` (enroll script, token file `0600`), and `runcmd` | Creates user `jenkins`. Runs the agent under a systemd unit written by the script |
| **Kubernetes DaemonSet** | `Secret` (token) + `DaemonSet` with an `initContainer` (`curlimages/curl`) that enrolls with `hostname=$(NODE_NAME)` from the downward API and writes the response to an `emptyDir`, and a main container `jenkins/inbound-agent` that reads the name, secret and URL from that volume | One agent per Kubernetes node |
| **systemd unit** | `/etc/jenkins-agent/token` (0600), `/usr/local/bin/jenkins-agent-enroll` (curl + jq), and `jenkins-agent.service` with `ExecStartPre=` enroll, `ExecStart=` java, `Restart=always` | Targets an existing Linux host |
| **Windows service** | PowerShell: `Invoke-RestMethod -Method Post -Headers @{Authorization="Bearer $token"}`, a secret file with an ACL, and registration as a service (`New-Service` running a wrapper script) or a scheduled task at startup | Uses `os=windows`, which gives the `C:\jenkins\agent` default |

## Acceptance

- If a maintainer copies a snippet and runs it unchanged on a matching machine, the machine enrolls and connects (US4-1, quickstart scenario Q6).
- The rendered HTML for readers does not contain the default token's value or its 6-character prefix (US4-2).
- After rotation, the snippets show the new default token (US4-3).
