# Quickstart: validating Git Sync

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

A run guide for proving the feature works end to end once it is implemented. It contains no implementation code; endpoint shapes are in the contracts.

## Prerequisites

- Docker, pnpm, and `uv` at the version required by `apps/api/pyproject.toml`.
- `./setup.sh` run once (creates `apps/api/.env`).
- For manual scenarios: a GitLab instance you control (a local container on a private address is ideal for the destination tests) and/or a GitHub organisation where you can install a GitHub App; a way for the provider to reach your Plane API (same Docker network, or a tunnel).

## 1. Automated checks

```bash
# Backend: migrations are consistent with the lockfile
cd apps/api && uv run python manage.py makemigrations --check --dry-run

# Backend: Git Sync unit and contract tests
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k git_sync

# Backend: full suite (regressions in activity, permissions, instance configuration)
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v

# Frontend and shared packages
pnpm check
pnpm turbo run test --filter=@plane/services
pnpm --filter=@plane/i18n sync:check
```

Expected: everything passes. The Git Sync suites must include, and pass, the abuse cases listed in section 3.

## 2. Manual scenarios

Start the stack (`pnpm dev`, API via `docker-compose-local.yml`). Sign in as an instance admin who is also a workspace admin, with a project `WEB` that has states *In Review* and *Done*.

### A. Connect a private-network code host (US1, SC-001, SC-006)

1. Settings → Integrations → Git Sync → add self-managed GitLab with a base URL on a private address and a valid group token → **Test connection**.
   Expected: refused with a message that an instance administrator must approve the destination; the code host's access log shows **no** request.
2. In the admin app → Git Sync → Approved destinations, add the host. Do not restart anything.
3. Test again. Expected: per-check HTTP status, elapsed time and response excerpt; the token does not appear in the excerpt. Save.
4. Expected after save: connection listed as active with a webhook address; the webhook secret is shown once. Reload the page and inspect the network responses: no token, no secret.
5. Edit the base URL without re-entering the token. Expected: refused (`credentials_required`).
6. As a non-admin member: connections are listed without the webhook address; create/edit/test/delete are refused.

### B. Link a repository and see activity (US2, SC-002)

1. Project settings → Git Sync → Link repository → pick the connection → search → link.
2. Open a merge/pull request titled `Fix login redirect (web-123)`.
   Expected: within 30 s, WEB-123 → Development shows the PR with title, author, state and CI status, linking to the code host.
3. Mention `FIN-7` (a project that has not linked the repository) in the same PR. Expected: nothing on FIN-7; nothing about FIN-7 in the summary comment.
4. As a guest restricted to their own items, request the Development endpoint of someone else's item. Expected: same refusal as the item itself.
5. Unlink. Expected: the existing entry remains; a new PR mentioning `WEB-123` adds nothing.

### C. Automation and attribution (US3, SC-003, SC-010)

1. Map *PR opened → In Review* and *PR merged → Done*. Open, then merge, a PR mentioning the item.
   Expected: two state changes; each activity entry shows "via Git Sync", the PR link, and the credited user or the Git Sync bot.
2. Redeliver the merge event from the provider's webhook UI. Expected: no second activity entry, no second notification.
3. Push a commit whose author e-mail is a workspace admin's Plane e-mail from an unconnected provider account. Expected: credited to the Git Sync bot, provider login shown.
4. Move the item to *Done*, then open another PR mentioning it. Expected: it stays in *Done*.

### D. Summary comment (US4, SC-007)

1. On a private linked repository, open a PR referencing two items. Expected: one Plane comment listing both, within a minute.
2. Edit the PR title to drop one reference; change the other item's state in Plane. Expected: the same comment is edited both times; no second comment.
3. Give an item the title `@everyone <img src=x onerror=alert(1)> [x](https://example.com) #1 **bold**` and re-check the comment on GitHub and on GitLab. Expected: shown literally; nobody is notified; no link, image or formatting is produced.
4. Link a public repository. Expected: summary comment off for that link; turning it on shows the disclosure warning and requires confirmation.

### E. Actions (US5, SC-008)

1. On WEB-123 click **Create branch**. Expected: branch `web-123-<slug>` on the default branch's head, shown in Development, recorded in activity under your name.
2. Click it again. Expected: a clear "branch already exists" error; nothing new in Plane.
3. **Open draft PR**. Expected: a draft PR/MR with the identifier in the title.
4. As a guest, call both action endpoints directly. Expected: refused.

### F. Personal connection (US6)

1. Profile → Connections → connect GitHub/GitLab. Expected: connection appears for you only.
2. Copy the callback URL from step 1 before it completes and open it in another user's session. Expected: rejected; nothing stored. Re-open it in your own session after completing. Expected: rejected (single use).
3. As another project admin, try to browse repositories or create a link with that connection's id. Expected: `404`.
4. Link a repository through your personal connection. Expected: you must confirm the delegation notice.
5. Remove yourself from the workspace (or deactivate the user). Expected: connection disabled, authorization gone, link shown as needing a new connection.

### G. Sync log and replay (US7, SC-004)

1. Open Settings → Integrations → Git Sync → Log. Expected: inbound deliveries and outbound calls from the scenarios above; `Authorization` / `PRIVATE-TOKEN` values masked; rate-limit headers readable.
2. Replay the merge delivery. Expected: processed again, no duplicate state change, activity or comment.
3. As a project admin who is not a workspace admin: only entries for your project's repositories; content withheld for a repository shared with a project you do not administer.

### H. Legacy migration (US8, SC-009)

1. Seed a workspace with legacy `WorkspaceIntegration` / `GithubRepositorySync` rows. Open the Git Sync settings page as a member. Expected: nothing migrates.
2. Open it as a workspace admin. Expected: the same repositories linked to the same projects; connection shown as needing re-authorization if the installation is not reachable.
3. Reload. Expected: no duplicates. The legacy integrations page shows the read-only banner.

### I. Feature switch (FR-052)

In the admin app turn Git Sync off for the workspace. Expected: settings pages, Development panel and actions disappear; the API answers `404`; a webhook delivery gets the generic rejection.

## 3. Abuse cases that must fail (SC-004, SC-005, SC-006)

Each is an automated contract or unit test; all must end in refusal with no side effect.

| # | Attempt | Expected |
|---|---------|----------|
| 1 | Base URL `http://169.254.169.254/`, `http://127.0.0.1:8000/`, `http://[::1]/`, `http://[::ffff:10.0.0.1]/`, a public hostname that resolves to a private address, and the Plane host itself | Refused before any request; on Cloud regardless of approvals |
| 2 | Provider answers a test or API call with a redirect to another host / to an internal address | Not followed; no credential sent; `redirect_to_other_host` |
| 3 | `Link: rel="next"` pointing at another host | Listing stops with an error; no credential sent |
| 4 | Host approved, DNS later re-pointed at a metadata address | Refused (needs a network approval) |
| 5 | Delivery with no signature, wrong signature, SHA-1 only, unknown key, oversized body | Identical generic rejection; nothing stored |
| 6 | Workspace B's connection delivers an event naming a repository id linked only by workspace A | Recorded as rejected for B; A unaffected |
| 7 | Same delivery id sent on two connections | Both processed independently |
| 8 | Create a link with another workspace's connection id, another member's personal connection id, or a repository id the connection cannot see | `404` / `repository_not_accessible` |
| 9 | PR in a public repository, opened by an account without write access, mentioning many identifiers | Listed on eligible items only; no state change; no summary comment unless the link opted in |
| 10 | Reference to an item in a project not linked to the repository | No row, no comment row, no log disclosure |
| 11 | Restricted guest requests Development data for another user's item via app and public API | Refused on both |
| 12 | OAuth callback without a matching start, in another user's session, or replayed | Rejected; nothing stored |
| 13 | GitHub installation callback carrying an installation id the signed-in user cannot access | Rejected |
| 14 | Seeded secret values searched for in every API response, the sync log, instance-configuration responses and captured application logs | No occurrence |
| 15 | Project member (non-admin) links/unlinks/changes automation; guest runs an action; member reads the sync log or replays | Refused |
| 16 | Forged webhook payload claiming a PR is merged when the provider says it is open | No merge automation (state comes from the provider re-read) |

## 4. Done when

- Sections 1 and 3 pass in CI.
- Scenarios A–I behave as described on at least one GitHub and one GitLab host.
- `pnpm check` and the i18n sync check are clean, and new files carry the copyright header.
