Created the [Data Rooms specification](specs/001-data-rooms/spec.md) in `specs/001-data-rooms/`. All 16 items in the [quality checklist](specs/001-data-rooms/checklists/requirements.md) passed. No clarification markers remain. The specification is ready for `$speckit-plan`.

The specification resolves the four open PRD questions: deadlines use the owner’s time zone at scheduling, the index omits page counts, visitors receive no 24-hour reminder, and activity exports use CSV only.

It also records three access decisions for planning. Creating a room requires authority to share the source folder externally. Bidder indexes preserve room-wide citation numbers while showing only granted documents. On-premises CRM webhooks require an instance-approved destination.