Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/plane-0009-dashboards-speckit-20261208-150248-3c588e/specs/001-custom-workspace-dashboards/tasks.md) for Custom Workspace Dashboards. The checklist has **56 tasks**, including 11 for setup, foundations, and release acceptance.

| Story | Tasks | Independent test |
|---|---:|---|
| US1 · Build and present | 11 | Build all five Plane widget types, save and reload the layout, exercise viewer actions, and verify five-minute presentation refresh. |
| US2 · Collaborate and share | 7 | Compare owner and guest results after warming the cache, duplicate as a guest, revoke access, and transfer ownership. |
| US3 · Send a scheduled snapshot | 10 | Compare scheduled and manual deliveries, then unsubscribe one recipient and retry both flows. |
| US4 · Publish and embed | 8 | Inspect warmed page, embed, and PNG responses for aggregate-only content, then verify rotation, revocation, and expiry. |
| US5 · Display an external metric | 9 | Verify refresh cadence and masked credentials, then simulate a failure and check the last good value or unavailable state. |

**Suggested MVP** is US1, the private dashboard authoring and presentation workflow. The checklist places US2 next and identifies parallel test work for every story. Digest and publication work can proceed after US2, with coordination on shared files.

Validated all 56 checklist entries for sequential IDs, story labels, and file paths, and verified 74 citations against the data model. No extension hooks were configured.