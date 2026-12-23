Created the Scheduled Backups specification in `specs/001-scheduled-backups`.

- **SPECIFY_FEATURE_DIRECTORY:** `specs/001-scheduled-backups`
- **SPEC_FILE:** [spec.md](/data/tmp/ec2-user/agent_worktrees/outline-0004-scheduled-backups-speckit-20261222-200352-5cb235/specs/001-scheduled-backups/spec.md)
- **Checklist:** [requirements.md](/data/tmp/ec2-user/agent_worktrees/outline-0004-scheduled-backups-speckit-20261222-200352-5cb235/specs/001-scheduled-backups/checklists/requirements.md) — all items pass; no unresolved template markers.
- **Assumptions recorded:** personal collections are excluded, destinations are S3-compatible storage, retention is a simple archive count, and backup status is visible to members, viewers, and guests.

`.specify/feature.json` now points to the feature directory. No extension hooks were configured. The spec is ready for the next Spec Kit step, `$speckit-clarify` or `$speckit-plan`.