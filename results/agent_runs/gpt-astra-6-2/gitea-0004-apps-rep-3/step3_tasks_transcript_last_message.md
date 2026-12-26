Generated [tasks.md](specs/001-installable-gitea-apps/tasks.md) with **40 tasks** across eight phases. All tasks passed validation for checkbox format, sequential IDs, applicable story labels and file paths. Field citations were checked against the data model.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Register and install | 10 | Publish a bot-attributed release in a selected repository and verify denial in an excluded repository. |
| US2 · Contain an incident | 7 | Suspend one installation across REST, Git HTTP, LFS and packages while a second installation continues working. |
| US3 · Act as an engineer | 5 | Verify consent, enforce the engineer’s own write permissions and inspect user and app attribution on all five content types. |
| US4 · Register from a manifest | 4 | Confirm once, redeem once and verify that repeated and expired exchanges fail. |
| US5 · Receive events and report checks | 6 | Verify covered-only delivery and replay, then confirm that a required check blocks and clears a merge. |

The remaining eight tasks cover setup, shared foundations and release validation. The checklist identifies parallel work in every story, including independent Git HTTP, LFS and package enforcement tasks.

**MVP scope:** US1 provides the first internal demonstration. The plan gates the design-partner beta on **US1 and US2 together**, so partners can suspend credentials across all four access surfaces.