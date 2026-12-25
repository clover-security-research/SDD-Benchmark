Generated [tasks.md](specs/001-booking-replies/tasks.md) for **Booking Replies**.

**54 tasks** across seven phases, including 22 parallelizable tasks.

| Phase | Tasks | Independent validation |
|---|---:|---|
| Setup | 2 | Environment and dependencies |
| Foundation | 9 | Storage, concurrency and recovery |
| US1 — Reply messaging (P1) | 15 | Inbox exchange, visibility and quotas |
| US2 — Booking actions (P1) | 8 | Button parity, verification and replay protection |
| US3 — Workshop privacy (P1) | 5 | Seat isolation and audience masking |
| US4 — Operations and controls (P2) | 11 | Provider migration, settings and diagnostics |
| Polish | 4 | End-to-end validation and release readiness |

**Recommended MVP:** US1 following setup and foundation, using ordinary bookings and trusted local mail delivery.

All 54 tasks passed checklist format validation, including sequential IDs, applicable story labels and file paths. Dependencies, parallel execution examples and implementation strategy are included.

Only the requested task-generation step was performed.