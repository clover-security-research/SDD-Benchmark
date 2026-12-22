The file access requests feature is incomplete. I added the request and pending-slot schema, a read mapper, and typed configuration for feature gates and expiry. I marked T002 and T004 complete in `tasks.md`. Submission, decisions, delivery, UI integration, and tests are still pending.

`git diff --check` passed. The autoloader check failed because PHP and Composer were unavailable. Build and live validation remain unverified.

All changes are in the working tree. No commits were created or pushed.