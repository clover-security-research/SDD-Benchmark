Created the [Support Desk implementation plan](specs/001-support-desk/plan.md) for feature `001-support-desk` on the detached checkout, along with four supporting artifacts:

- [Research decisions and alternatives](specs/001-support-desk/research.md)
- [Data model and ticket lifecycle](specs/001-support-desk/data-model.md)
- [Portal, staff API, email and event contracts](specs/001-support-desk/contracts/interfaces.md)
- [Quickstart and release validation guide](specs/001-support-desk/quickstart.md)

The plan keeps each existing group conversation as the ticket and identifies where Discourse needs extensions for mail routing, attachment access and desk-specific file retrieval. It records the assumption that the inclusive 250 MB limit means 250,000,000 bytes.

Verified the artifact links and checked for extension hooks. None were configured. Work stopped after Phase 1 design, as requested.