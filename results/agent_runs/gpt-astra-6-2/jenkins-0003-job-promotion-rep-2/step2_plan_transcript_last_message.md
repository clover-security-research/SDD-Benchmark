Completed the technical implementation plan for `001-job-bundle-promotion` in the existing detached HEAD checkout.

- [Implementation plan](specs/001-job-bundle-promotion/plan.md)
- [Research decisions](specs/001-job-bundle-promotion/research.md)
- [Data model and request lifecycle](specs/001-job-bundle-promotion/data-model.md)
- [Bundle format contract](specs/001-job-bundle-promotion/contracts/bundle.md)
- [UI, CLI and remote interface contract](specs/001-job-bundle-promotion/contracts/interfaces.md)
- [Quickstart validation guide](specs/001-job-bundle-promotion/quickstart.md)

The main implementation risk is atomic import. The plan calls for promotion and ordinary Jenkins item edits to share mutation coordination so a failed import can roll back without overwriting a concurrent edit.

All local document links resolve. The project constitution contains only template placeholders, and no planning hooks were registered. Runtime validation awaits implementation.