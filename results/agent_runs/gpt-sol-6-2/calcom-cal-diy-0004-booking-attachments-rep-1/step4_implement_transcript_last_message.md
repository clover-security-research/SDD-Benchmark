Implemented Booking Attachments and marked all 36 [Spec Kit tasks](specs/001-booking-attachments/tasks.md) complete. Changes are in the working tree.

Both migrations applied cleanly. All 17 targeted tests, Biome checks, and `yarn type-check:ci --force` passed. Local smoke tests verified scoped downloads, 40-seat isolation, reschedule transfers, signed webhook revocation, and first-email dispatch within 90 seconds during a stalled import.

Hosted sharing providers and live payment settlement remain unverified. [Verification and rollout notes](specs/001-booking-attachments/quickstart.md)