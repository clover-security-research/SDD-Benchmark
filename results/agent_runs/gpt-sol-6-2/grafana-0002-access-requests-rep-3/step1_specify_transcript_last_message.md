Created the [Access Requests & Just-in-Time Access specification](specs/001-access-requests/spec.md) in `specs/001-access-requests` and registered the feature directory for downstream Spec Kit steps.

All 16 items in the [requirements checklist](specs/001-access-requests/checklists/requirements.md) passed. The spec has no unresolved clarification markers and is ready for `$speckit-plan`.

The spec resolves the PRD’s conflicting self-approval language in favor of four-eyes review and reserves on-call auto-approval for single-approval policies. It also requires verified Slack decisions, limits what request previews disclose, and requires operator authorization for custom on-call destinations. The four open product questions are recorded as deferred.