# Contract: `kubectl access` command surface

**Feature**: `001-workload-access-jit` | **Gate**: `WorkloadAccessRequests` | **Toggle**: `KUBECTL_ACCESS=1` (spec Assumptions, open question 1) | **Plan**: [../plan.md](../plan.md)

The command set lives in `staging/src/k8s.io/kubectl/pkg/cmd/access/` and is registered only when `KUBECTL_ACCESS=1` is set in the environment. Without it, the subcommand is not registered and `kubectl` behaves exactly as before. Krew packaging is out of scope (spec Assumptions).

## Subcommands

| Command | Purpose | Spec reference |
|---------|---------|----------------|
| `kubectl access request` | File a request | FR-001 to FR-007, US1 |
| `kubectl access list` | List requests in a namespace; `--pending`, `--mine`, `--all-namespaces` | US3 AS1 |
| `kubectl access get NAME` | Show request, history with field diffs, and sessions | US3 AS4, US7 |
| `kubectl access approve NAME` | Approve (requires approval rights) | FR-008 |
| `kubectl access deny NAME --reason TEXT` | Deny with reason | FR-012 |
| `kubectl access update NAME` | Add or remove targets, change verbs, duration, reason | FR-018 |
| `kubectl access revoke NAME` | Revoke (approver) | FR-023 |
| `kubectl access complete NAME` | Complete (requester) | FR-021 |
| `kubectl access token NAME` | Print a grant token for a terminal service | FR-036 |
| `kubectl access sessions NAME` | List sessions with sequence, user, verb, target, times, state | FR-030, SC-003 |
| `kubectl access replay NAME --session N` | Replay recorded session with original timing | FR-030, US7 AS1 |

## `request` flags

| Flag | Meaning | Default |
|------|---------|---------|
| `--namespace`, `-n` | Namespace (one only) | current context |
| `--pod NAME` | Pod target (repeatable) | — |
| `--workload KIND/NAME` | Workload target: Deployment, StatefulSet, DaemonSet, Job (repeatable) | — |
| `--node NAME` | Node target (repeatable); verbs limited to exec and attach | — |
| `--verbs` | Comma list of `exec`, `attach`, `port-forward` | `exec` |
| `--duration` | Go duration, >0 and ≤ 8h | `1h` |
| `--reason` | Required, free text | — |
| `--incident` | Optional incident reference | — |
| `--severity` | `sev1`..`sev4`, optional | — |
| `--session-limit` | Optional integer ≥ 1 | unset |

A request with targets in two namespaces is refused client-side with the same message the server returns (spec edge case).

## Output

- Human-readable table by default.
- `-o json` and `-o yaml` for scripting (standard kubectl output flags).
- `request` prints the request name on stdout. Scripts can capture it.
- `replay` writes the terminal output to stdout with original timing, and a timing summary to stderr when `--no-delay` is not set.

## Errors

Errors state the specific cause and the next step, using the same strings as the server (see [api.md](./api.md)). Client-only validation (duration, targets across namespaces) uses the same wording.

## Exit codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | Server refusal or client validation error (message on stderr) |
| 2 | Usage error (standard kubectl behaviour) |

## What is not changed

- `kubectl exec`, `kubectl attach`, `kubectl port-forward` take no new flags (FR-014).
- `kubectl auth can-i` reports standard RBAC. It does not reflect JIT coverage in Alpha. The docs must say so, because `can-i` will say no for JIT-only access.
