Implemented scoped API tokens, connected-app consent, scheduled secret rotation, and administrator inventory, activity, and revocation. The changes are in the working tree. Nothing was committed or pushed.

All 104 targeted backend tests and the full Node suite passed. Django checks and migration consistency passed. Lint passed with `gitlint` skipped because the checkout lacks `upstream/main`. Chromium verified token creation and claim, inventory filtering, and revocation. A controlled HTTPS receiver verified rotation signatures, and a simulation completed 1,800 rotations.

An approved rotation hook defaults to 30 days when the proposal omits an interval. Receipts and expiry reminders for bot tokens go to the bot owner.

Marked 41 of 45 tasks complete. T042–T045 remain open for client releases, the GA label change, native-client and translated accessibility checks, and design-partner measurements. [Tasks](/data/tmp/ec2-user/agent_worktrees/zulip-0010-api-tokens-speckit-20261209-044941-347c9e/specs/001-api-tokens-apps/tasks.md) · [Verification notes](/data/tmp/ec2-user/agent_worktrees/zulip-0010-api-tokens-speckit-20261209-044941-347c9e/specs/001-api-tokens-apps/quickstart.md)