Created the [Shared Build Links specification](./specs/001-shared-build-links/spec.md) in `specs/001-shared-build-links/`. All 16 [quality checklist](./specs/001-shared-build-links/checklists/requirements.md) items passed. No clarification markers remain. The specification is ready for `$speckit-plan`.

The main decision was to give the PRD’s mandatory expiry guarantee precedence over its retention exception. Links to builds marked **Keep this build forever** still expire and can be extended while live.

The specification also records that aborted builds trigger deferred delivery, QR codes and custom branding are deferred, and eight assumed launch languages are named.