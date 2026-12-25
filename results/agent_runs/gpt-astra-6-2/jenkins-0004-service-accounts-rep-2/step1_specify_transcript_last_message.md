Created [spec.md](specs/001-service-accounts/spec.md) in `specs/001-service-accounts/`. All 16 [quality checklist](specs/001-service-accounts/checklists/requirements.md) items passed. No clarification markers remain. The specification is ready for `$speckit-plan`.

Four assumptions resolve conflicts in the PRD and materially affect behavior:

- Shared-folder grants require the owner to hold the delegated permissions in the target folder.
- One rule can cover both mirrors, with the owner explicitly selecting their trusted issuers.
- Exchanged tokens may be reused only when authorization and pipeline attribution match.
- Folder members can retest saved claim values. Fresh verification requires a supplied ID token because exchange history does not retain reusable credentials.

The specification also settles the four open product questions: use **service account**, show **last used**, defer Bitbucket support, and leave the original bot user active after import.