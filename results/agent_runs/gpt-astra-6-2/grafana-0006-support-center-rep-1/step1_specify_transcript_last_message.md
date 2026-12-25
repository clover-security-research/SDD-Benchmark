Created the [Support Center specification](./specs/001-support-center/spec.md) in `specs/001-support-center`. All 16 items in the [quality checklist](./specs/001-support-center/checklists/requirements.md) passed. No clarification markers remain. The specification is ready for `$speckit-plan`.

The specification records three decisions that affect product behavior:

- Share links expire seven days after creation by default. Downloads do not extend their lifetime.
- **Copy as cURL** preserves shareable request details and indicates where the engineer must supply credentials.
- Organization recipes may change logging only within their organization. A recipe requiring a process-wide override needs instance-admin authority.

The PRD’s four open questions are also resolved: HAR bodies render as text, Cloud defaults to 2,000 log lines, archives remain `.tar.gz`, and profiling steps are deferred beyond GA.