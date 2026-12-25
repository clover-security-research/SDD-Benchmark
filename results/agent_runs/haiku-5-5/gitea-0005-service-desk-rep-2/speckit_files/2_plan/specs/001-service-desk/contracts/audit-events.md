# Contract: Audit events

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Research**: [R16](../research.md)

Recorded through `services/audit` with actions defined in `models/audit/action.go`. Scope is the desk repository.

| Action | When | Metadata |
|---|---|---|
| `repository:desk:enable` | Desk enabled (FR-033, spec US1.4) | Actor, repository. |
| `repository:desk:disable` | Desk disabled (FR-033, spec US1.4) | Actor, repository. |
| `repository:desk:teams` | Agent teams changed (FR-033, spec US1.4) | Teams added and removed. |
| `repository:desk:web_form` | Web form toggled (FR-033, spec US1.4) | New value. |

The spec requires audit events for these four changes only. Auto-reply edits, image-download toggles and escalations are not audited in 1.27; they are visible through the repository's normal history and the issue timeline.
