# Contract: audit, warnings, metrics, messages

**Audit annotation**: key `imageverification.policy.k8s.io/<policy-name>`; value JSON `{images, digests, decision: allow|deny, failOpen, reasons}`. Fail-open adds `failOpen:true`.

**Warning** (Warn action): `ImageVerificationPolicy "<policy>": image "<ref>" (digest <digest>) <result>: <check>; <remedy>`.

**Rejection** (Enforce): `image "<ref>" denied by ImageVerificationPolicy "<policy>": <failed check>. <remedy>`; tag-only: `... is referenced by tag; pin it by digest (<repo>@sha256:...)`. Unreachable dependency messages name the host.

**Metrics** (alpha stability, `apiserver_imageverification_*`):
- `decisions_total{policy, action, result}`
- `fail_open_total{policy}`
- `cache_requests_total{result=hit|miss}`
- `verification_duration_seconds{policy, outcome}` histogram
