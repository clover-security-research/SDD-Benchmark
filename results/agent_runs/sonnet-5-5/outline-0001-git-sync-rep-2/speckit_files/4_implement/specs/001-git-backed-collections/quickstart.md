# Quickstart: Validating Git-Backed Collections

Prerequisites: Node and yarn as per the repository, Docker for Postgres and Redis, and the dev environment from the repository's contributing guide. For provider-level checks use a Gitea container (it runs well on a private network address, which also exercises approved hosts).

## 1. Automated checks

```bash
yarn db:migrate
yarn test server/services/git
yarn test server/queues/tasks/GitInboundSyncTask.test.ts
yarn test server/queues/tasks/GitOutboundSyncTask.test.ts
yarn test server/routes/api/gitLinks
yarn test server/policies/gitLink.test.ts
yarn tsc
yarn lint
```

Expected: all pass. The suites cover the scenarios named in [spec.md](./spec.md) per user story, including webhook verification matrix, attribution matrix, redaction, SSRF and approved hosts, conflict copies, loop prevention and force-push recovery.

## 2. End-to-end scenarios (use the `verify-outline` skill for a real instance)

1. **Link and first import (US1)**: start a Gitea container, add a repo with `docs/a.md`, `docs/sub/index.md`, `docs/sub/b.md`. As a manager, approve the Gitea host (admin settings), link a collection, run Test connection, save. Expect: webhook URL and secret shown, documents appear with nesting, run history shows the commit.
2. **Credential handling**: paste a clone URL with `user:token@`. Expect: displayed URL has no credentials, `gitLinks.info` and logs contain no token.
3. **Push flow (US2)**: configure the webhook with the shown secret. Push add, edit, rename and delete. Expect: collection matches within seconds, renamed document keeps its history, deleted file archives the document. Send a webhook with a wrong secret: expect rejection and no change.
4. **Outbound (US3)**: edit a published document twice within 60 seconds. Expect one commit, authored by the editor and committed by "Outline". Edit the same file in Git, edit again in Outline. Expect `<name>.outline-conflict.md` and the document conflict notice.
5. **Attribution (US4)**: push commits by a verified member, an outsider and an unverified claimed email. Expect member, owner "via Git" and owner "via Git".
6. **Status (US5)**: revoke the token and push. Expect badge with last good commit, failed run in the panel, manager-only request and response detail, none for a public share viewer.
7. **Private network (US6)**: before approval, linking the Gitea address is refused. After approval it works. A markdown image pointing at an internal address is not fetched.
8. **Offboarding (US7)**: suspend the owner. Expect "Paused: owner is no longer eligible" within a minute and no commits. Take over as another manager and expect catch-up. Unlink and expect documents kept and credentials gone.
9. **Recovery (US8)**: skip a delivery, push again, force-push. Expect the collection matches head each time. Click Sync now.
10. **Read-only**: a from-Git-only link makes documents read-only with a notice. Unlinking restores editing.

## 3. Evidence to capture

Screenshots of the badge, panel and settings, the run history rows, and `git log --format='%an|%cn|%s'` of the repository showing author and committer.
