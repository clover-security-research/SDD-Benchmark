Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0003-email-in-speckit-20261211-172903-ce4669/specs/001-email-to-outline/tasks.md) for **Email to Outline**. It contains **38 tasks**. All tasks passed checklist validation for sequential IDs, story labels, and file paths.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Forward email into a collection | 8 | Forward formatted mail and verify one published page, protected originals and files, sender attribution, and confirmation. |
| US2 · Manage collection email | 6 | Enable, copy, rotate, and disable an address. Verify revocation and permission-filtered history. |
| US3 · Reply to comments from email | 4 | Reply to a resolved thread and verify cleanup, attribution, reopening, and ordinary notifications. |
| US4 · Append email to a running log | 4 | Send concurrent appends and verify both persist once. Check that an ineligible suffix falls back to filing a new page. |
| US5 · Connect a self-hosted mail provider | 3 | Follow both provider walkthroughs and verify inline and stored delivery, internal image copying, and disablement. |

The other 13 tasks cover setup, shared infrastructure, and final validation. The dependency graph identifies parallel work within each story and sequences changes to the shared worker.

**Suggested MVP:** Complete setup, foundation, and US1 using a seeded collection address. Add US2 for a self-service pilot. Only the Spec Kit task-generation step was performed.