Created the [Time Tracking specification](./specs/001-time-tracking/spec.md) in `specs/001-time-tracking/`. It covers six user journeys, from logging time through approving weeks and exporting billing and contractor payouts.

All 16 [quality checklist](./specs/001-time-tracking/checklists/requirements.md) items passed. The specification is ready for `$speckit-plan`, with no unresolved clarification markers.

The assumptions section records decisions that affect access and payment: monetary values are restricted to billing managers and workspace admins, authors cannot approve their own weeks, and contractor payouts use one file per currency.