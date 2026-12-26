Completed the Spec Kit planning step for `001-booking-attachments` on a detached HEAD checkout.

- [Implementation plan](specs/001-booking-attachments/plan.md)
- [Research decisions](specs/001-booking-attachments/research.md)
- [Data model](specs/001-booking-attachments/data-model.md)
- [Interface contracts](specs/001-booking-attachments/contracts/attachments.md)
- [Quickstart validation guide](specs/001-booking-attachments/quickstart.md)

The plan uses AGENTS.md as its engineering baseline because the constitution is an unratified template. One integration point needs verification during implementation: the checkout retains instant-booking schema fields, but the repository review found no dedicated web creation path.

All local Markdown links resolve. No extension hooks were configured. Application code and tests were untouched.