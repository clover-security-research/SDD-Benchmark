Generated [tasks.md](specs/001-deployment-environments/tasks.md) with **45 tasks**. The recommended MVP is US1 after setup and foundation. The full 1.28 pilot includes US1–US4, with shared governance in US5 for 1.29.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Scoped credentials | 10 | Inspect runner payloads and confirm only the released staging job receives staging values. |
| US2 · Production review | 7 | Verify distinct-person quorum, terminal rejection and review of only explicitly selected attempts. |
| US3 · Release window | 5 | Verify early approval preserves the deadline, a same-named tag is denied and retries receive fresh gates. |
| US4 · Audit reconstruction | 4 | Reconstruct outcomes after environment deletion and detect altered or truncated evidence. |
| US5 · Shared governance | 8 | Verify an external decision and an administrator override affect only their respective attempts. |

The remaining 11 tasks cover setup, foundation and final validation. The checklist identifies four foundation tasks that can start together and one parallel test pair per story.

Validated all 45 checklist entries for sequential IDs, phase-appropriate labels and explicit file paths. Only task generation was performed.