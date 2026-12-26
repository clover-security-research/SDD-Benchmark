Created and validated the [Support Center specification](./specs/001-support-center/spec.md) in `specs/001-support-center/`. All 16 items in the [requirements checklist](./specs/001-support-center/checklists/requirements.md) passed. No clarification markers remain.

The specification records the decisions that affect product behavior. Share links expire from creation, even after a download. Copied cURL commands omit reusable credentials. Org bundles exclude sensitive logs that cannot be attributed to the org, and logging changes that cannot be isolated require server-admin authority.

The four open PRD questions are resolved: HAR bodies render as text, Cloud defaults to 2,000 log lines, and ZIP export and profiling steps are deferred beyond GA.

The specification is ready for `$speckit-plan`.