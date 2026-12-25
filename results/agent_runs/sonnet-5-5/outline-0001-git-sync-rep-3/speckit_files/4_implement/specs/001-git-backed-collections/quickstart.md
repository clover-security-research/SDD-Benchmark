# Quickstart: validating Git-backed collections

## Prerequisites

- `yarn install`, local Postgres and Redis as for normal development (`yarn dev:backend`).
- A throwaway Gitea (or GitHub/GitLab) repository with a `docs/` folder containing a few Markdown files and a token with repository write access.
- For a private-network Git host: add it to `ALLOWED_PRIVATE_IP_ADDRESSES` and restart.
- Optional beta gating: set `GIT_SYNC_BETA_TEAM_IDS` to the test team id.

## Automated checks

```bash
yarn db:migrate
yarn test plugins/git-sync
yarn test server/models/GitLink.test.ts
yarn test server/policies/document.test.ts
yarn tsc
yarn lint
```

## Scenarios (map to spec user stories)

1. **Link and import (US1)**: as a collection manager open the collection's Git settings, save a link, run *Test connection* with a wrong token and confirm status code and body are shown with the token redacted, then with the right token. Expect documents and nesting to appear and a first run in the sync panel.
2. **Push to Outline (US2)**: configure the webhook address and secret in the repository, push a modified, an added and a removed file. Expect update, creation, archive; push to another branch changes nothing; replay the same delivery and a request with a bad or missing signature and expect no change (identical `202` bodies).
3. **Outline to Git (US3)**: edit a published document in a two-way link; after about a minute expect one commit with the editor as author and "Outline" as committer, and `resource` in front matter. Edit in both places and expect `<name>.outline-conflict.md` plus the document notice. Confirm a *From Git only* collection is read-only.
4. **Status (US4)**: view as reader, manager and share visitor; check what each sees. Break the token and confirm the manager sees redacted request and response.
5. **Authorship (US5)**: push as a verified member, a non-member and with a member's unverified email; check revision authors and *via Git* labels.
6. **Ownership (US6)**: suspend the owner; expect a paused link within a minute and no changes; take over with a new token and expect catch-up to the branch head; unlink and confirm secrets are gone and documents remain.
7. **Private networks (US7)**: link a host not in the allowlist (refused with the operator message), then one that is (works), then a URL that redirects to an internal address (refused), and an `http://` URL (refused).

For a real-app run with screenshots use the `verify-outline` skill.
