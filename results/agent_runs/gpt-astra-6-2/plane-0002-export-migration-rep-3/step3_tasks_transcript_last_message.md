Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/plane-0002-export-migration-speckit-20261226-000922-b576be/specs/001-workspace-vault/tasks.md) with **52 tasks** for Vault workspace export, backup and migration.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Export a workspace | 13 | Race two submissions, compare the archive with expected live records and attachment bytes, and verify member download, link expiry and audit history. |
| US2 · Keep nightly backups | 10 | Trigger one occurrence twice, retry a failed delivery, then verify hosted expiry preserves history and the customer copy. |
| US3 · Clone a template workspace | 11 | Clone twice and verify distinct IDs, local references, creator rights and matching attachments. Confirm a name collision leaves the existing workspace intact. |
| US4 · Migrate across instances | 7 | Restore an older archive by upload and HTTPS. Verify preserved IDs, grants and bytes, then revoke target authority and confirm no partial changes. |

The remaining **11 tasks** cover setup, shared foundations and final validation. **18 tasks** are marked for parallel work, with examples for each story.

**Suggested MVP:** T001–T020 deliver encrypted export, member download and audit. All 52 checklist entries passed validation for sequential IDs, checkbox syntax, phase-appropriate story labels and file paths.