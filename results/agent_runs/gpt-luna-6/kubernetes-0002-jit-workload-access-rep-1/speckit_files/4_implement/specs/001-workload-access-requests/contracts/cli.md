# CLI Contract: `kubectl access`

The alpha command group is added to staged `kubectl`. It uses the current kubeconfig, namespace, authentication, and Kubernetes API RBAC. Existing `kubectl exec`, `attach`, and `port-forward` commands remain the standard session entry points; the API server enforces request scope transparently.

## Commands

| Command | Purpose |
|---|---|
| `kubectl access request create` | Submit pod/workload/node targets, actions, duration, reason, and optional incident reference/severity/session limit. Requester identity is taken from the current authenticated context. |
| `kubectl access request get NAME` | Show scope, requester, phase, decision, expiration, and policy constraints. |
| `kubectl access request list` | List requests readable in the selected namespace. |
| `kubectl access request approve NAME` | Approve as the authenticated approver; server rejects the requester's UID. |
| `kubectl access request deny NAME --reason TEXT` | Deny with an auditable reason. |
| `kubectl access request update NAME` | Change active targets/actions/duration as the requester. The CLI displays the resulting expiration and event ID. |
| `kubectl access request complete NAME` | End the request as the requester. |
| `kubectl access request revoke NAME --reason TEXT` | End it as an authorized approver. |
| `kubectl access request events NAME` | Follow or list request lifecycle events, including sev1 escalation. |
| `kubectl access request sessions NAME` | List session metadata and recording availability. |
| `kubectl access session replay SESSION` | Replay an authorized exec/attach recording using original timing. |
| `kubectl access credential NAME --audience AUDIENCE` | Obtain a request-bound short-lived credential for a terminal service. Writes the credential only to stdout when explicitly requested in machine-readable mode; never includes it in logs or history. |
| `kubectl access node-session NAME` | Ask the controller to create the approved request's node debug pod, then print its pod reference for ordinary `kubectl exec`/`attach`. |

`request create` accepts repeated `--pod`, `--workload KIND/NAME`, or one `--node` target and repeated `--action exec|attach|port-forward`. `--duration` defaults to `1h`; the server remains authoritative for defaults and policy limits. Workload kinds are Deployment, StatefulSet, DaemonSet, and Job.

## Terminal service flow

The engineer calls `kubectl access credential NAME --audience <terminal-service-audience>` while authenticated as the request requester. The terminal service presents the returned bearer credential to the Kubernetes API server. The credential does not grant scope by itself: each stream is checked against the live request and policy, attributed to the engineer, and recorded under the same request. A request extension does not extend a previously issued credential.

## Output and errors

Human-readable output includes current phase and exact target/action/duration constraints. `-o json` returns the Kubernetes resource representation for scripting. Permission failures name the needed request action or RBAC subresource. Validation errors name the invalid field and accepted limit. Credentials are suppressed from human-readable output; machine-readable credential output is an explicit opt-in.
