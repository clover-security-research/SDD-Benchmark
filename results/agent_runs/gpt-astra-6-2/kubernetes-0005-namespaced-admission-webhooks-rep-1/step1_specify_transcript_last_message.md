Created [spec.md](./specs/001-namespaced-admission-webhooks/spec.md) in `specs/001-namespaced-admission-webhooks/`. All 16 [quality checklist](./specs/001-namespaced-admission-webhooks/checklists/requirements.md) items passed. No clarification markers remain. The specification is ready for `$speckit-plan`.

The main decision for review is **outage recovery**. A team can pause its own configuration, while platform webhooks continue to apply. This preserves platform guardrails and means a platform-owned outage still requires platform recovery.

The specification also records assumptions about trusted team membership, delegated Namespace labels, authorization for credential and review destinations, and redaction of sensitive diagnostics.