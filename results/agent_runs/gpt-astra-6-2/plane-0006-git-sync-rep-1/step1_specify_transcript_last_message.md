Created the [Git Sync feature specification](specs/001-git-sync/spec.md) in `specs/001-git-sync/`. It contains six user journeys, 29 functional requirements, and six measurable outcomes. All 16 [quality checklist](specs/001-git-sync/checklists/requirements.md) items passed. No clarification markers remain.

The specification records five decisions from the PRD’s open questions:

- Closing a PR without merging leaves the item’s state unchanged by default.
- Draft PRs are tracked immediately and hidden until the reader selects **Show drafts**.
- Custom branch-name templates are deferred to v1.1.
- After the last repository link is removed, commits referenced in item history are retained indefinitely. Other commits expire after 90 days if the repository is still unlinked.
- Summary comments collapse lists of more than ten items and display the count.

The specification is ready for `$speckit-plan`. Only the specification step was run.