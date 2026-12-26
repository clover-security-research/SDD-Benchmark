Generated [tasks.md](./specs/001-plugin-hub/tasks.md) with **41 dependency-ordered tasks** for Plugin Hub. The recommended MVP is **US1 plus setup and foundation**: an author can submit a signed build, an account member can inspect it, and the build remains ineligible for installation until approval.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Submit an internal build | 9 | Inspect the signer, version and submitted status. Verify another account cannot read the release. |
| US2 · Review once for the account | 5 | Compare a successor with its last approved release. Verify only a curator can approve the exact revision. |
| US3 · Install a configured plugin | 11 | Automatically provision only the enrolled stack, manually install on the other, and run a dashboard query without re-entering credentials. |
| US4 · Control fleet updates | 5 | Verify a pinned stack stays on its release while an unpinned stack advances, then unpin and confirm convergence. |

The remaining **11 tasks** cover setup, foundation and rollout. Each story identifies parallel test work. All 41 tasks passed checklist-format validation for sequential IDs, applicable labels and file paths. No extension hooks were configured.