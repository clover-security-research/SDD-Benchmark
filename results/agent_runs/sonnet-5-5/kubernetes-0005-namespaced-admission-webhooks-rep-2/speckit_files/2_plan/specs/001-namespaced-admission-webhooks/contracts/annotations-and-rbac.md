# Contract: Annotations, Labels, RBAC Verbs

| Key | On | Value | Semantics |
|-----|----|-------|-----------|
| `<teamLabelKey>` (default label `team`) | Namespace | team name | Claimed team. Alone it grants no coverage. |
| `admission.k8s.io/team-recognized` | Namespace | team name | Coverage applies only if equal to the team label value. Writes need verb `recognize-team` on `namespaces/<name>`; otherwise 403 `recognizing team membership requires the "recognize-team" permission on namespaces`. |
| `admission.k8s.io/paused-until` | NS*WC | RFC 3339 | Suspends only that config until the time passes. Max 30 min ahead at write. |
| `admission.k8s.io/published-to` | Secret | `ns:<n>,team:<t>,...` | Consumers allowed to reference the Secret from another namespace. |
| `admission.k8s.io/published-hosts` | Secret | `host1,host2` | The only hosts that may receive the value. |

## Protected Namespace keys (not changeable or vetoable by team webhooks)
`pod-security.kubernetes.io/*`, the team label key, `admission.k8s.io/team-recognized`, all keys whose domain is `kubernetes.io` or `k8s.io` or ends with `.kubernetes.io` / `.k8s.io`; plus `spec`, `metadata.finalizers`, `status`. The operator may extend the list but never shrink the built-ins.

## RBAC
- New ClusterRole rules in the aggregated `admin` and `view` roles (see rest-api.md).
- New verb `recognize-team` on `namespaces`; granted to no bootstrap role other than `cluster-admin`.
