Created the [Data Rooms specification](./specs/001-data-rooms/spec.md) in `specs/001-data-rooms/`. All 16 [quality checklist](./specs/001-data-rooms/checklists/requirements.md) items passed. No clarification markers remain. The specification is ready for `$speckit-plan`.

The specification resolves the PRD’s four open questions: deadlines use the owner’s time zone, the index omits page counts, visitors receive no 24-hour reminder, and activity exports use CSV only.

It also records three access assumptions for review: creating a room requires authority to share its folder externally, bidder index exports include only granted documents, and private-network webhook destinations require instance approval.