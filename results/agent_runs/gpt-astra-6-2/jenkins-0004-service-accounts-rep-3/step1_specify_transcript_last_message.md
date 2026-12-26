Created [spec.md](specs/001-service-account-access/spec.md) in `specs/001-service-account-access/`. All 16 [quality checklist](specs/001-service-account-access/checklists/requirements.md) items passed. No clarification markers remain.

The specification records four decisions where the PRD’s proposed behavior conflicted with its access-control or attribution goals. Shared-folder grants require delegation rights on the target. Mirror rules explicitly identify trusted issuers. Token reuse requires matching authority and pipeline identity. Folder readers can replay diagnostic claims without retrieving a reusable credential.

The specification is ready for `$speckit-plan`. Only the specification step was run.