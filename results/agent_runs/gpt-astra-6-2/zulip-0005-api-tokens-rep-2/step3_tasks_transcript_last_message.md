Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/zulip-0005-api-tokens-speckit-20261225-135020-5a1eb9/specs/001-api-tokens-connected-apps/tasks.md) with **44 tasks**. The suggested MVP is **US1 after setup and foundation**: a contractor can read only the selected channels, and a bot can post only where authorized.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Limited integration access | 9 | Verify channel limits across history, search, files and a held poll. Check bot sends and expiry. |
| US2 · Browser app connection | 6 | Race two claims after consent. Exactly one returns a secret. An approved expansion preserves it. |
| US3 · Delegated approval | 4 | Reject a stale review, then approve current terms and verify attribution, notifications and unchanged requester permissions. |
| US4 · Credential rotation | 7 | Verify both secrets during overlap, rejection of the old secret at the deadline, and identical payloads across retries. |
| US5 · Review and retirement | 8 | Deactivate one user during overlap and verify immediate revocation, retained profile history and continued access for unaffected users. |

The remaining **10 tasks** cover setup, foundation and release verification. **13 tasks** are marked for parallel execution, with examples for every story. All 44 checklist entries passed validation for sequential IDs, phase-appropriate story labels and file paths. No extension hooks were configured.