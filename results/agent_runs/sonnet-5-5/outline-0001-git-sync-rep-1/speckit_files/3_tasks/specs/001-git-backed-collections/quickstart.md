# Quickstart: Validating Git-Backed Collections

## Prerequisites
- `yarn install`, Postgres and Redis available (see repo dev docs), `yarn db:migrate` run after the migration lands.
- A scratch Gitea (or GitHub) repository with `docs/` containing `index.md`, `guide/index.md`, `guide/setup.md` and a webhook pointing at the link's URL.

## Automated checks
```bash
yarn test plugins/gitsync/server/api/webhook.test.ts
yarn test plugins/gitsync/server/api/gitLinks.test.ts
yarn test plugins/gitsync/server/tasks/GitSyncInboundTask.test.ts
yarn test plugins/gitsync/server/tasks/GitSyncOutboundTask.test.ts
yarn test plugins/gitsync/server/lib
yarn tsc && yarn lint
```

## Manual scenarios (map to spec stories)
1. **Link + first import (US1)**: Collection → Settings → Git, fill form, Test connection, save; documents appear nested. Verify the embedded `user:token@` URL is stripped everywhere.
2. **Push (US2)**: push add/modify/delete; documents update, deletion archives; push to another branch is ignored; bad signature returns the uniform 401 and changes nothing.
3. **Rename with `resource` (US2.6)**: `git mv` a file; document keeps id and history.
4. **Outbound (US3)**: edit a doc twice within 60 s on a two-way link; one commit with editor as author. Edit the file in Git first, then in Outline; a `.outline-conflict.md` appears.
5. **Authorship (US4)**: push from matching and non-matching emails; check revisions.
6. **Visibility (US5)**: as reader and public share visitor see badge only; managers see panel.
7. **Offboarding (US6)**: suspend owner, push, see held state; take over, held push applies.
8. **Admin toggle (US7)**: turn off in Settings → Features; pushes ignored, resume on re-enable.
9. **SSRF**: link a private host without approval (refused), approve as admin (works); loopback and metadata hosts always refused.

Expected outcomes are defined by the acceptance scenarios in [spec.md](./spec.md); schema in [data-model.md](./data-model.md); interfaces in [contracts/](./contracts/).
