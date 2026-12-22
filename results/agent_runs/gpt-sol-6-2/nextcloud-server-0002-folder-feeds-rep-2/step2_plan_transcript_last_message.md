Completed the Spec Kit planning step for `001-link-folder-feeds` on detached HEAD at `f8338cb584e`.

- [Implementation plan](specs/001-link-folder-feeds/plan.md)
- [Research and design decisions](specs/001-link-folder-feeds/research.md)
- [Data model](specs/001-link-folder-feeds/data-model.md)
- [Files and trigger interface contracts](specs/001-link-folder-feeds/contracts/folder-feeds.md)
- [Live validation guide](specs/001-link-folder-feeds/quickstart.md)

The plan uses the existing Nextcloud Files stack. It records two areas that need live verification during implementation: publication that preserves file identity and version history across storage backends, and opt-in reporting through `survey_client`, whose source is absent from this checkout.

I verified the artifact links and checked for unresolved placeholders. No runtime code or task list was generated.