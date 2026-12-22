Completed the Spec Kit planning step for `001-import-history`. The checkout remains at detached HEAD `3ed5a54415`.

- [Implementation plan](specs/001-import-history/plan.md)
- [Research and design decisions](specs/001-import-history/research.md)
- [Data model](specs/001-import-history/data-model.md)
- [API and web interface contract](specs/001-import-history/contracts/history-import.md)
- [Validation quickstart](specs/001-import-history/quickstart.md)

The plan uses ZIP/ZIP64 range reads for linked previews and an opt-in chronological read mode that preserves existing message IDs and permalinks. It calls for a dedicated Teams DM adapter because the current converter handles channel messages.

Only planning artifacts were created. Implementation and test execution remain for later steps.