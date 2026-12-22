Implemented the core Moderation Appeals flows in the working tree, including case filing and verification, staff review and remedies, the public register, and admin CSV reporting. **32 of 45 Spec Kit tasks are marked complete.** Nothing was committed or pushed. [Task checklist](specs/001-moderation-appeals/tasks.md)

Verification passed for 104 RSpec examples, including the multisite CSV check, plus the QUnit register test, frontend build, migrations, and lint.

Private attachments currently use PostgreSQL. Native local and S3 storage, external previews, and parts of the capture, backfill, and acceptance coverage remain open. Partner and GA measurements require live rollout data. [Validation record](specs/001-moderation-appeals/quickstart.md#local-implementation-record)