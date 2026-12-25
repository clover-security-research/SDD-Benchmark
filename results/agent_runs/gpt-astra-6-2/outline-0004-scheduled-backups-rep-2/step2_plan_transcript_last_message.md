Created the [technical implementation plan](./specs/001-scheduled-backups/plan.md) for `001-scheduled-backups`. The Git checkout remains detached.

The plan preserves existing manual JSON exports, adds a minute-level check for due backups, and verifies archives before restore writes. It records UTC as the default workspace time zone and requires explicit authorization for customer storage identities.

Supporting artifacts include [research decisions](./specs/001-scheduled-backups/research.md), the [data model](./specs/001-scheduled-backups/data-model.md), [RPC and UI contracts](./specs/001-scheduled-backups/contracts/backups.md), the [archive and restore contract](./specs/001-scheduled-backups/contracts/archive.md), and the [validation guide](./specs/001-scheduled-backups/quickstart.md).

Verified all local document links. The workflow stopped after Phase 1 design, before task generation or implementation.