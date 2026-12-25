# Quickstart: Validating Git-Backed Collections

Scenarios that prove the feature works. Formats and rules are in [contracts/](./contracts) and [data-model.md](./data-model.md).

## Prerequisites

- Dependencies installed (`yarn install`), PostgreSQL and Redis running, `yarn db:migrate` done.
- For end-to-end checks, Docker and the `verify-outline` skill, which starts an isolated Outline.
- A Gitea 1.20+ container with HTTPS on the same Docker network, a repository with a `docs/` folder, and a token with repository write access. Gitea must allow webhooks to the Outline address (`[webhook] ALLOWED_HOST_LIST`). Outline must trust its certificate (`NODE_EXTRA_CA_CERTS` for a test authority).
- Enable the beta for the workspace with the script from research R21.

## Automated checks

```bash
yarn test plugins/git-sync
yarn test server/policies/collection.test.ts server/policies/document.test.ts
yarn test server/models/helpers/OKFHelper.test.ts
yarn tsc && yarn lint
```

GitHub and GitLab are covered by recorded responses in the shared provider suite. Before the beta, also run scenarios 1 to 3 by hand against github.com and a GitLab instance.

## Scenarios

### 1. Link and import (US1)

1. Put in `docs/`: `a.md`, `guide/index.md`, `guide/child.md`, `loose/x.md`, a relative image, and `bad.md` with broken front matter.
2. As a collection manager open the collection menu → **Git**, paste `https://user:<token>@<host>/<owner>/<repo>.git`, leave the token empty, **Test connection**, save.

**Expect**: a matching tree with an empty "loose" parent; the image displays; `bad.md` is listed as skipped; webhook URL and secret are shown; the saved URL has no credentials. Search the database, event list, API responses and logs for the token: no plain-text match.

Repeat the test with a wrong token, a wrong path, and a URL that returns an HTML page. The three results are clearly different.

### 2. Push to Outline (US2)

With the webhook connected, push one commit that edits `a.md`, renames `guide/child.md` and deletes `loose/x.md`. Keep `a.md` open in a browser with unsaved typing in another paragraph, and a comment on an unchanged paragraph.

**Expect**: changes within 15 s; the typing and the comment anchor remain; the renamed document keeps its id; the deleted one is archived. A force push to an older commit gives the older content. Deleting the whole folder gives an error and archives nothing.

### 3. Outline to Git (US3)

1. Edit `a.md` three times in a minute. **Expect** one commit about 60 s after the first edit, with the editor as author.
2. Create a draft, then publish it. **Expect** no commit, then a file with `resource`.
3. Move, then archive a document. **Expect** a moved, then a removed file.
4. Edit the same document on both sides before the sync. **Expect** Git's content in the document and in `a.md`, Outline's content in `a.outline-conflict.md`, and a notice.
5. Wait for the webhook of each commit. **Expect** no further commit or revision.

### 4. Private-network server (US4)

Without `ALLOWED_PRIVATE_IP_ADDRESSES`: as a non-admin manager, test the link. **Expect** an approval message, and no request in the Gitea log. Approve as admin and test again: it works without a restart.

Then check that these are refused: approving `localhost`, `169.254.169.254` or the Outline host; a redirect to another host; and the approved name after it is pointed at another private address.

### 5. Webhook security (FR-018 to FR-020)

Send each request to the endpoint with no proof, a wrong secret, another link's secret, an unknown id, and no provider header. **Expect** identical 401 responses and no queued task. Send a validly signed payload that claims files were removed. **Expect** no change.

### 6. Attribution (US5)

Push as a member, a suspended member and an unknown address. **Expect** the member credited *via Git*; the others under the link owner with the author's name and *via Git*. Edit in Outline afterwards: the mark disappears from "last edited by" and stays in history.

### 7. Visibility (US6)

Break the token and compare the panel as manager, reader and public visitor with the table in [contracts/api.md](./contracts/api.md#link-presentation).

### 8. Owner leaves (US7)

Suspend the owner while a large import is running, then push. **Expect** the import to stop, status *Paused*, managers notified, no stored token, nothing applied. Take over with a new token: the missed push arrives.

### 9. Settings (US8)

- Change the repository URL without a token: refused, and no request sent.
- Turn the workspace setting off, push and edit, then turn it on: nothing moves, then both sides catch up.
- Unlink: the credentials row is gone, the webhook returns 401, and documents remain.
- Switch to From Git only: synced documents are read-only in the editor, REST and MCP, and can still be commented on.

### 10. Convergence (SC-004)

Run the randomized engine test. It applies random adds, edits, renames and removals to both sides of an in-memory provider, with crashes injected after each step, and checks that both sides match except for reported conflicts and skips.
