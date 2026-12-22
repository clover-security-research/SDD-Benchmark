Generated [Channel Feeds tasks.md](/data/tmp/ec2-user/agent_worktrees/zulip-0009-channel-feeds-speckit-20261208-233913-211d94/specs/001-channel-feeds/tasks.md) with 41 dependency-ordered tasks. All tasks passed checklist format validation for checkboxes, sequential IDs, story labels, and file paths.

| Story | Tasks | Independent verification |
|---|---:|---|
| US1 · Subscribe a topic | 8 | Preview five items, save and confirm only three post once, then deactivate the creator and verify delivery continues. |
| US2 · Follow a Zulip view | 8 | Open links signed out, move a topic, change access with a warmed cache, and verify reset invalidates old links. |
| US3 · Maintain a feed | 5 | Pause, edit and resume as a subscribed non-creator. Verify deduplication and a single failure notice that updates on auto-pause. |
| US4 · Use a company-network source | 4 | Verify admin-approved preview and polling, the building icon, and rejection of member designation attempts. |
| US5 · Transfer subscriptions | 5 | Round-trip OPML across realms, verify destination mapping, and confirm subscriptions awaiting credentials or approval stay pending. |

The remaining 11 tasks cover setup, shared infrastructure, and release verification. The plan identifies parallel backend and web test work for every story, plus independent implementation work within US1 and US2.

**Suggested MVP:** US1 after the shared foundation. The planned beta also includes outbound links, maintenance, company-network sources, and legacy RSS setup. OPML is gated for GA.