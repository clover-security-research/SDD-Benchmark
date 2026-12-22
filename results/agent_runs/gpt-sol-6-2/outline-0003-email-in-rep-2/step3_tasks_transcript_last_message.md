Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0003-email-in-speckit-20261209-010329-3ac707/specs/001-email-to-outline/tasks.md) for Email to Outline. It contains **31 tasks**, including 23 across five user stories and 8 for setup, shared infrastructure, and verification.

| Story | Tasks | Independent verification |
|---|---:|---|
| US1 · File email | 6 | Forward a message with a table, inline image, and PDF. Verify one published page, one confirmation, correct attribution, and authorized file access. |
| US2 · Reply by email | 4 | Reply to a forwarded notification for a resolved thread. Verify the reply is attributed to the actual sender, quoted text is removed, and the thread reopens. |
| US3 · Manage collection email | 6 | Enable, copy, rotate, and disable an address. Verify reader and manager permissions and confirm retired addresses stop accepting writes. |
| US4 · Append email | 3 | Send concurrent appends to a readable, read-only page. Verify both sections persist and ineligible targets fall back to ordinary filing. |
| US5 · Connect a provider | 4 | Test direct and stored messages through SES and Mailgun, including explicitly trusted private origins. |

The dependency order allows the SES and Mailgun adapters, MIME conversion and provenance, and reply parsing and signed routing to proceed in parallel. The suggested MVP is US1 with a seeded address and authenticated intake fixture. Live email also requires address issuance from US3 and one provider adapter from US5.

Validated sequential IDs, checklist syntax, story labels, file paths, and data-model citations. Only the Spec Kit tasks step was performed.