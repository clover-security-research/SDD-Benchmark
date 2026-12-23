Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0003-email-in-speckit-20261222-160813-ea3d0e/specs/001-email-to-outline/tasks.md).

- **34 tasks:** US1: 9, US2: 10, US3: 4, US4: 4, US5: 4; setup and foundation: 2; polish: 1.
- **Parallel work:** SES and Mailgun adapters can proceed separately; delivery-history cleanup can proceed alongside client history work; later stories can be staffed separately once their dependencies are complete.
- **Independent criteria:** US1 verifies address management, visibility, and workspace controls. US2 verifies authenticated email capture, page content, attribution, attachments, confirmation, and deduplication. US3 verifies append behavior and missing-target fallback. US4 verifies authorized threaded replies and rejection of ineligible senders. US5 verifies recent outcomes, page links, retention, and manager-only access.
- **MVP:** US1 is the smallest increment; US1 plus US2 delivers usable email capture.
- **Format check:** All tasks have checkboxes, sequential IDs, appropriate story labels, and file paths. No extension hooks are configured. Test-writing tasks were omitted because the spec does not explicitly request them.