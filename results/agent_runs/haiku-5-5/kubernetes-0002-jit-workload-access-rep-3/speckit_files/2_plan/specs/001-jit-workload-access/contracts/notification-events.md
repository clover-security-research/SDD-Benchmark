# Contract: Request Events and Notification Payloads

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Research**: R-7

Every lifecycle transition produces one Kubernetes `Event` on the request and, when configured, one webhook delivery. Both come from the controller, so ordering is consistent (research R-7). Webhook failure never blocks requests or sessions (FR-026).

## 1. Kubernetes Events

Emitted in the request's namespace, `involvedObject` set to the request, `reason` from the table below. Message names the actor and reason where present.

| Transition (FR) | `reason` | `type` |
|---|---|---|
| Filed (FR-025) | `WorkloadAccessRequested` | Normal |
| Approved (FR-010) | `WorkloadAccessApproved` | Normal |
| Denied (FR-011) | `WorkloadAccessDenied` | Warning |
| Scope change pending (FR-014) | `WorkloadAccessChangeRequested` | Normal |
| Scope change applied (FR-015) | `WorkloadAccessChangeApplied` | Normal |
| Revoked (FR-022) | `WorkloadAccessRevoked` | Warning |
| Completed (FR-018) | `WorkloadAccessCompleted` | Normal |
| Expired (FR-048) | `WorkloadAccessExpired` | Normal |
| Escalated, sev1 after 10 min (FR-024) | `WorkloadAccessEscalated` | Warning |
| Recording failure (A-9) | `WorkloadAccessRecordingFailed` | Warning |

Session start and end are audit records, not Events (FR-036). See §3.

## 2. Webhook payload

`POST` to the configured URL, `Content-Type: application/json`. Delivery is at least once with bounded retries; the receiver de-duplicates on `eventId`.

```json
{
  "apiVersion": "access.k8s.io/v1alpha1",
  "kind": "WorkloadAccessEvent",
  "eventId": "<uuid>",
  "type": "Approved",
  "time": "2026-12-24T13:00:00Z",
  "request": {
    "namespace": "payments",
    "name": "req-7f3a",
    "uid": "<uid>",
    "verbs": ["exec"],
    "targets": [{"pod": {"name": "api-0"}}],
    "durationSeconds": 1800,
    "severity": "sev2",
    "incidentRef": "INC-1234"
  },
  "actor": {"username": "alice@example.invalid", "uid": "<uid>"},
  "diff": []
}
```

Rules:
- `actor` is the identity that caused the transition (requester for filing, completion, and widening requests; approver for approval, denial, revocation; `system:serviceaccount:kube-system:workloadaccess-controller` for expiry and escalation).
- `diff` is populated only for `ChangeRequested` and `ChangeApplied`, as `[{"field": "spec.targets", "from": [...], "to": [...]}]`. Matches FR-015.
- `reason` (free text) is included for `Denied` and `ChangeRequested` only, to keep payloads small.
- Recording content never appears in a payload (A-5 limits exposure to readers of the request).
- The receiver must not treat a payload as authorization. Access is decided only by the apiserver (FR-036).

Escalation payload has `type: "Escalated"`, with `recipients` set to `approvers` and `clusterOperators`. It never changes request phase (FR-024, A-3).

## 3. Audit records

The apiserver writes audit annotations on the pod stream request, consumed through the standard audit pipeline:

| Annotation key | Value |
|---|---|
| `access.k8s.io/request` | Request name |
| `access.k8s.io/session` | Session name |
| `access.k8s.io/requester` | Requester username |
| `access.k8s.io/approver` | Approver username |
| `access.k8s.io/verb` | `exec`, `attach`, `port-forward` |
| `access.k8s.io/event` | `session.start`, `session.end`, `session.refused` |

Request lifecycle changes (approval, denial, scope change, revocation) are audited by the existing request-update audit entries. The annotations above add identity linkage, so operators can join session starts to approvals (FR-036).

## 4. Compatibility

`v1alpha1` payloads may change within Alpha. Receivers should ignore unknown fields. A `v1beta1` payload contract is out of scope for this plan (A-1).
