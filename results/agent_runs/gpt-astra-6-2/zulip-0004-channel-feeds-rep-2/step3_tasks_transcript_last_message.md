Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/zulip-0004-channel-feeds-speckit-20261225-134920-58eee5/specs/001-channel-feeds/tasks.md) with **45 tasks**. All tasks passed checklist validation for sequential IDs, applicable labels, and file paths.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Deliver a publication | 12 | Preview six items without posting, save the newest three, then deliver a seventh exactly once. |
| US2 · Follow a Zulip view | 8 | Verify personal and public feeds without cookies, then recheck access after a topic move, permission change, or link reset. |
| US3 · Maintain a feed | 6 | After creator deactivation, have a subscriber pause, edit, and resume without duplicates. Verify the failure notice and automatic pause. |
| US4 · Connect an internal source | 5 | Verify an unapproved preview makes zero internal connections and an approved source previews and delivers. |
| US5 · Transfer a feed list | 5 | Import using matched and fallback channels. Verify protected entries stay paused until configured. |

The remaining nine tasks cover setup, shared prerequisites, and release verification. **US1 is the recommended MVP.** After the shared foundation, US2 can proceed alongside US1. The checklist also identifies parallel test work within every story.