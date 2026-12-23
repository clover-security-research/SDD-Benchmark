Implemented all 46 tasks and marked them complete in [tasks.md](/data/tmp/ec2-user/agent_worktrees/zulip-0005-api-tokens-speckit-20261222-205329-66f14f/specs/001-api-tokens-connected-apps/tasks.md).

The feature includes scoped tokens, connected-app approval and claiming, rotation and expiry jobs, organization policies and inventory, notifications, API documentation, and settings UI. I also fixed the upload scope mapping and placed the admin inventory in the visible organization settings section.

Verification passed: 15 backend tests, JavaScript tests, the settings Puppeteer test, Django and migration checks, OpenAPI validation, targeted lint, and desktop/narrow-width visual checks. The E2E test uses DOM activation for the admin detail button because Puppeteer mouse and keyboard events aren’t delivered to it inside the settings modal.

Changes remain uncommitted, with no staged files.