Created the [Git-Backed Collections specification](specs/001-git-backed-collections/spec.md) in `specs/001-git-backed-collections/`. All 16 items in the [requirements checklist](specs/001-git-backed-collections/checklists/requirements.md) passed. No clarification markers remain.

The specification resolves the PRD’s four open questions: From Git only makes synced pages read-only in Outline, each collection links to one folder, outbound edits use a 60-second window, and initial imports appear in both Settings → Import and the collection’s sync panel.

It also records how offboarding works: the former owner immediately loses personal access, while the existing link continues syncing within its collection until a manager takes over or unlinks it.

Ready for `$speckit-plan`.