Created the [Git-backed collections specification](./specs/001-git-backed-collections/spec.md) in `specs/001-git-backed-collections/`. All 16 [requirements checklist](./specs/001-git-backed-collections/checklists/requirements.md) items passed. The specification has no unresolved clarification markers and is ready for `$speckit-plan`.

The specification records four decisions for v1:

- **From Git only** makes linked content read-only in Outline. Existing comment permissions still apply.
- Each collection links to **one repository folder**.
- Outbound edits use a **60-second window** starting with the first pending edit. Continued typing does not postpone it.
- The initial import shows **progress and outcome** in **Settings → Import**.

It also resolves the tension between offboarding and sync continuity. Suspending the owner revokes their personal workspace access, while the existing link can continue syncing within its collection until another manager takes over.