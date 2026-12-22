Completed the Spec Kit planning step for Booking Attachments. Spec Kit reports `001-booking-attachments` as the feature branch. The checkout is at detached HEAD.

- [Implementation plan](specs/001-booking-attachments/plan.md)
- [Research and design decisions](specs/001-booking-attachments/research.md)
- [Data model](specs/001-booking-attachments/data-model.md)
- [Interface contracts](specs/001-booking-attachments/contracts/booking-attachments.md)
- [Validation quickstart](specs/001-booking-attachments/quickstart.md)

The plan selects PostgreSQL-backed storage as the built-in default, with optional private S3-compatible storage. It defines how booking and seat transactions claim files, how each delivery channel enforces access, and how link imports release the first email within the 90-second wait window.

The post-design gate review found no unresolved planning decisions. Work stopped after Phase 1 design.