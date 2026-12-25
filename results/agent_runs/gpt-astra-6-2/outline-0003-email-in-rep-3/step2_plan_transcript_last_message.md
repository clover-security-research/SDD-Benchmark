Completed the Spec Kit plan for `001-email-to-outline` in the detached checkout.

[Implementation plan](specs/001-email-to-outline/plan.md) · [Research decisions](specs/001-email-to-outline/research.md) · [Data model](specs/001-email-to-outline/data-model.md) · [Interface contracts](specs/001-email-to-outline/contracts/interfaces.md) · [Validation guide](specs/001-email-to-outline/quickstart.md)

The plan records one delivery limitation: if SMTP accepts a confirmation and the worker crashes before recording success, the worker must reconcile the attempt before retrying to avoid a duplicate.

Verified the planning documents’ local links. Application tests and provider walkthroughs are deferred to implementation.