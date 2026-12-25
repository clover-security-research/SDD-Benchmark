Created the [Directory Sync specification](./specs/001-directory-sync/spec.md) in `specs/001-directory-sync/`. All 16 [quality checklist](./specs/001-directory-sync/checklists/requirements.md) items passed. No clarification markers remain.

The spec resolves the four open questions: reactivation uses current directory memberships, provider badges appear only in management views, group names over 255 characters are rejected, and Member is the default role on every plan.

It also records two decisions where requirements conflict. Interactive access ends within 60 seconds, while existing integration credentials retain the PRD’s explicit 14-day handover. Sync logs preserve request and response structure but redact credentials before storage, display, or export.

The specification is ready for `$speckit-plan`.