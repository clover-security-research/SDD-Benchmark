Completed the Spec Kit implementation plan for **Add from Link and Folder Feeds**. Spec Kit selected `001-add-link-folder-feeds` in the detached checkout at `f8338cb584e`.

- [Implementation plan](specs/001-add-link-folder-feeds/plan.md)
- [Research and decisions](specs/001-add-link-folder-feeds/research.md)
- [Data model](specs/001-add-link-folder-feeds/data-model.md)
- [HTTP and UI contracts](specs/001-add-link-folder-feeds/contracts/interfaces.md)
- [Validation quickstart](specs/001-add-link-folder-feeds/quickstart.md)

The plan records the proposed API routes, scheduling and accounting design, and Files integration points. It identifies three implementation checks: preserving file identity and versions during publication, enforcing destination policy through configured proxies, and verifying the telemetry adapter against the shipped survey client, which is absent from this checkout.

This was a planning-only change. Runtime validation is documented in the quickstart.