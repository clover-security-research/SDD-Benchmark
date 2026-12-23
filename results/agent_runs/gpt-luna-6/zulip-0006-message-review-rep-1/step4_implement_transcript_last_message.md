Implemented the Message Review feature across the server, web app, APIs, migrations, notifications, and help center. All 47 tasks in [tasks.md](/data/tmp/ec2-user/agent_worktrees/zulip-0006-message-review-speckit-20261222-210921-9b28b7/specs/001-message-review/tasks.md) are marked complete.

The browser flow exposed and helped fix hand-off recipient parsing, queue visibility after hand-off, and bulk action ID serialization. Reviewer mobile pushes now carry queue counts and channel names without held-message content.

Validation passed: 25 message-review backend tests, the full Node suite, the message-review Puppeteer flow (including hand-off and bulk approval at 480px), schema checks (149 fixtures), lint, migration checks, and `git diff --check`.

Changes remain in the working tree, unstaged and uncommitted.