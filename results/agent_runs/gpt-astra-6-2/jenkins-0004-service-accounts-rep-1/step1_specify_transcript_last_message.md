Created [spec.md](./specs/001-service-accounts/spec.md) in `specs/001-service-accounts/`. All 16 items in the [quality checklist](./specs/001-service-accounts/checklists/requirements.md) passed. The specification has no unresolved clarification markers and is ready for `$speckit-plan`.

Four assumptions resolve conflicts between the PRD’s proposed behavior and its access-control goals:

- Shared-folder grants require delegation authority and the selected permissions in the target folder.
- One rule can cover explicitly associated GitHub and GitLab mirrors. A matching repository name alone does not establish trust.
- Token reuse requires identical permissions, lifetime limits and workload attribution, so a PR job cannot receive a release job’s token.
- Folder readers can retest recorded claims. History never stores or reveals a reusable ID token.

The specification also resolves all four open product questions: show **last used**, ship GitHub Actions and GitLab CI in v1, use **service account** throughout, and preserve the original bot user after import.