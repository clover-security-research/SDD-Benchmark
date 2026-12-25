# Contract: Bootstrap Snippets

| ID | For | Prerequisites on the host |
|---|---|---|
| `cloud-init` | Cloud VM user data | cloud-init, systemd, `curl`, supported Java |
| `kubernetes` | Secret, ConfigMap, DaemonSet | Cluster can pull the inbound-agent image; nodes reach the controller |
| `systemd` | Existing Linux host, run as root | systemd, `curl`, supported Java |
| `windows` | Elevated PowerShell 5.1+ | .NET Framework 4, supported Java |

Prerequisites are shown above each snippet.

## Inserted values

Controller URL, pool name, and token (or `<ASK-A-POOL-MAINTAINER-FOR-A-TOKEN>` for readers). Each is quoted for its context. If the root URL is missing or contains characters that cannot be quoted safely, the tab shows the problem instead of snippets.

## Behavior of every snippet

1. Download `agent.jar` from the controller.
2. If saved details exist, start the agent with them.
3. If the agent stops, ask the controller whether those details are still known. Enroll again only on a definite "no such agent" or "wrong secret". On any other result keep them, wait and retry.
4. If there are no saved details, enroll, validate every value, save it, then start.
5. Delay before retry: random between half and all of 5 s, 10 s, 20 s … up to 5 min; reset after a connection lasting 10 min. Honor `Retry-After`.
6. Stop on answers marked *Stop* in [enrollment-api.md](enrollment-api.md#errors), with a clear log message, and do not let the service manager restart it in a loop.

## Security rules

- Token and agent secret appear only in files and on standard input; never in arguments or environment variables. Files are readable only by the service account (`0600`, or an ACL on Windows).
- Certificates are always verified; no option disables this.
- Response values must match `name` `[A-Za-z0-9._-]+`, `secret` `[0-9a-f]{64}`; `workDir` an absolute path without quotes or control characters. They are used only as quoted arguments: no `eval`, no `source`. A mismatch counts as failure.
- The agent runs as an unprivileged account (`jenkins`, UID 1000 in the container, a virtual service account on Windows).
- Kubernetes: the token is in a Secret mounted as a file, and saved details are on a `hostPath` directory private to this pool.

## Notes shown on the tab

- Warning when the root URL is not HTTPS.
- Token expiry time. A template used later than that needs a fresh token (see [rest-api.md](rest-api.md)).
