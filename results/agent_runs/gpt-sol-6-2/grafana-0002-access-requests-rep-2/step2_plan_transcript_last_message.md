Completed the Spec Kit planning step for `001-access-requests` in the detached checkout. The plan covers policy routing, request decisions, grant ownership and cleanup, notifications, and end-to-end validation.

- [Implementation plan](specs/001-access-requests/plan.md)
- [Research decisions](specs/001-access-requests/research.md)
- [Data model](specs/001-access-requests/data-model.md)
- [HTTP contract](specs/001-access-requests/contracts/http.md) and [UI contract](specs/001-access-requests/contracts/experience.md)
- [Validation quickstart](specs/001-access-requests/quickstart.md)

The plan treats data-source requests as eligible only where Grafana has a working managed permission provider. In this OSS checkout, the existing adapter cannot apply user grants, so those requests would show as unavailable.

Application code and task generation were outside this planning step.