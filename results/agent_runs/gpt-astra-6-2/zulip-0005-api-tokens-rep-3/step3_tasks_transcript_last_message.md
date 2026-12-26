Generated [tasks.md](specs/001-api-tokens-apps/tasks.md) for **API Tokens & Connected Apps**. All 40 tasks passed checklist validation for sequential IDs, phase-appropriate story labels, and file paths. Eleven test tasks can run in parallel within their respective stories.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Scoped script and bot access | 9 | Verify channel limits across history and live events, bot authorship, and independent expiry. |
| US2 · Browser consent | 4 | Sign in, approve once, race two claims, and verify expansion preserves the original credential. |
| US3 · Administrator referral | 4 | Revise a referred proposal, reject stale approval, and verify the acting identity after approval. |
| US4 · Scheduled rotation | 6 | Verify signed delivery, uninterrupted reads during overlap, predecessor cutoff, and retry cancellation. |
| US5 · Inventory and departure | 7 | Deactivate a user, verify immediate denial for both generations, and inspect affected integrations. |

The remaining 10 tasks cover setup, shared foundations, and release verification. **The suggested internal MVP is phases 1–3**: issue a two-channel reporting credential and a separate send-only bot credential, then verify both through settings and the API.