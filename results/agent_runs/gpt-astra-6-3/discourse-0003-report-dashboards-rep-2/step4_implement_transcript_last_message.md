Implemented report dashboards in `plugins/discourse-data-explorer`, including dashboard editing, cached results, scheduled deliveries, sharing, embeds, access withdrawal, and configuration transfer.

**Verification passed**
- 842 plugin RSpec examples
- 36 focused dashboard examples, including browser tests
- 155 QUnit tests
- Migration smoke checks and lint

Three tasks remain open for partner performance measurements, manual accessibility and visual checks, and longitudinal rollout evidence. I documented these in `quickstart.md`. The isolated test database also used a substitute for an unavailable vector extension unrelated to dashboard functionality.

All changes remain in the working tree, uncommitted and unpushed.