Generated [tasks.md](./specs/001-workspace-vault/tasks.md) with **39 tasks**. The suggested MVP is phases 1–3: an admin can export a workspace, and a member can resume the audited download on another device.

| User story | Tasks | Independent acceptance check |
| --- | ---: | --- |
| US1 · Export and download | 9 | Compare the archive with the live-data inventory, then resume on a second device using the original link. |
| US2 · Nightly backups | 6 | Retry a failed delivery, advance through retention expiry, and verify the customer copy persists. |
| US3 · Clone a template | 7 | Clone twice and verify distinct IDs, correct relationships, authorized roles and matching attachment bytes. |
| US4 · Migrate a workspace | 7 | Restore across installations with preserved IDs and verify that rejected imports leave the target intact. |

The remaining 10 tasks cover setup, shared foundations and release validation. Each story identifies tests that can be developed in parallel. Clone work can also proceed against a prepared archive while scheduling is under development.

Validated all 39 checklist entries for sequential IDs, applicable story labels and file paths. No extension hooks were configured.