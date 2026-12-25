# Research: Git Sync

Phase 0 output for [plan.md](./plan.md). Paths are relative to the repository root. No `NEEDS CLARIFICATION` items remain; choices made without a reviewer are marked **Assumed**.

## Findings in the existing code that shape the design

| # | Finding | Consequence |
|---|---------|-------------|
| F1 | `plane/utils/url_security.py` pins connections to a validated IP, but hard-codes `verify=True`, and `allowed_ips` / `allowed_hosts` override **every** block, including loopback and metadata | Reuse the pinning; add a per-address policy hook and a CA option (R2) |
| F2 | `is_blocked_ip` does not cover Azure's `168.63.129.16` (a public address), and AWS's IPv6 metadata address `fd00:ec2::254` is inside the private range an admin could approve | Explicit never-allowed list (R2) |
| F3 | `encrypt_data` / `decrypt_data` log errors and return `""`; the key is derived again on each call (100,000 PBKDF2 rounds) | Strict wrappers that raise, with a cached derived key (R3) |
| F4 | `InstanceConfigurationSerializer` returns decrypted secrets, and the GET response is cached in Redis for 2 hours | Git Sync instance secrets must be write-only there (R3) |
| F5 | `RequestLoggerMiddleware` logs `get_full_path()`, which on an OAuth callback includes `code` and `state` | Redact the query string on Git Sync callbacks (R5) |
| F6 | DRF's default throttle is 30 anonymous requests/minute per IP | The webhook receiver must set `throttle_classes = []`, or provider traffic is dropped |
| F7 | Celery discovers no tasks in `plane/bgtasks` by itself; scheduled ones are listed in `CELERY_IMPORTS` | Register Git Sync tasks there |
| F8 | Leaving a workspace and deactivating an account use `update()` / `bulk_update()`, so no signals fire | Check the owner's membership on every use, not through signals (R6) |
| F9 | The legacy backend was deleted in `a852e3cc5`; only models and an **unrouted** `settings/integrations` page remain. The deleted view stored `installation_id` straight from the request body | Legacy installations were never proven to belong to the workspace (R14). The old page must be routed again to show its banner |
| F10 | `WorkspaceIntegration.api_token` is a required CASCADE foreign key | Deleting legacy `APIToken` rows, even softly, would cascade into legacy data (R14) |
| F11 | Soft-deleting a row runs `soft_delete_related_objects`, which cascades or nulls relations asynchronously | Credentials are hard-deleted; use-time checks also test `deleted_at` |
| F12 | `IssueActivity` has no field for where a change came from | Add one nullable JSON field (R10) |
| F13 | `apps/web` has no test runner; `packages/services`, `packages/blocks` and `apps/live` use Vitest | Testable frontend logic goes in packages |
| F14 | `settings.IS_SELF_MANAGED` is the constant `True` here | Use it as the Cloud/self-managed switch; the Cloud build overrides it |

## R1. Where the code lives

- **Decision**: Follow the existing layout: models in `plane/db/models/git_sync/`, app endpoints in `plane/app/`, public API in `plane/api/`, instance endpoints in `plane/license/`, tasks in `plane/bgtasks/`. Domain logic goes in a plain package, `plane/git_sync/`, as `plane/authentication/provider` does. No new service, Django app or dependency (PyJWT, cryptography and requests are already present).
- **Rationale**: One migration history and lockfile entry; endpoints and tasks share one implementation of each rule.
- **Alternatives considered**: a separate connector service (new deployment unit, second copy of permission rules); a new Django app (against convention for models).

## R2. Outbound requests

- **Decision**: All provider traffic goes through `plane/git_sync/http.py`, built on `pinned_fetch`. Extend `pinned_fetch` with two optional arguments whose defaults keep current behaviour: `address_policy` (called with each resolved IP and port) and `verify` (`True` or a CA file path). Policy, in order:
  1. **Never allowed**: loopback, link-local, multicast, unspecified, reserved, IPv6 transition ranges, metadata addresses (`169.254.169.254`, `fd00:ec2::254`, `100.100.100.200`, `192.0.0.192`, `168.63.129.16`), and the resolved address and port of each Plane backing service (database and replica, Redis, broker, object storage, live server, SMTP, OTLP, Plane's own API).
  2. **Private** (RFC 1918, `fc00::/7`, `100.64.0.0/10`): refused when `IS_SELF_MANAGED` is false; otherwise needs an approved row for this host **and port** whose approved networks contain the address.
  3. **Public**: allowed.

  Every resolved address must pass. Resolution and checking happen per request, and the socket opens to the checked IP.
- **Approved networks**: an approval stores the addresses the host resolved to (as `/32` or `/128`); the instance admin may widen them to a CIDR. If DNS later returns another private address, requests stop and a new approval request appears in instance settings. Otherwise whoever controls the DNS name could redirect an approval to any internal host.
- **Origin rule**: the client takes a path, never a URL. Redirects are followed (at most 3) only for GET and only to the same scheme, host and port. Pagination links are parsed and refused if the origin differs.
- **TLS**: always verified. A custom CA bundle is written to a temporary file for the request. HTTP is accepted only when self-managed, and the response carries a warning.
- **Limits**: connect 5 s, read 15 s, 30 s total, 5 MB per response, 50 requests/s per connection (Redis token bucket), at most 5 attempts honouring `Retry-After`.
- **Alternatives considered**: `WEBHOOK_ALLOWED_IPS` / `WEBHOOK_ALLOWED_HOSTS` (environment change and restart, and can allow loopback); approval by hostname alone (DNS retargeting).

## R3. Secrets

- **Decision**: `plane/git_sync/secrets.py` wraps the existing Fernet scheme. `encrypt_secret` raises if encryption fails; `decrypt_secret` raises `SecretUnreadable`. Secrets live in their own table, `GitConnectionCredential`, which no serializer references and which is hard-deleted. Installation tokens cached in Redis are encrypted there too.
- **Instance secrets** (App private key, client secrets, App webhook secret) use `InstanceConfiguration` with `is_encrypted`. The serializer returns only `is_set` for `GIT_SYNC_*` secrets, and the PATCH view returns 400 if encryption yields an empty value.
- **Alternatives considered**: secrets as columns on the connection (one `fields="__all__"` away from a leak); a new key-management scheme (out of scope).

## R4. Webhook authentication and intake

- **Decision**: `POST /api/git-sync/webhooks/<connection_id>/` for GHES, GitLab and personal github.com connections; `POST /api/git-sync/webhooks/github/` for the github.com App. GitHub: HMAC-SHA256 of the raw body against `X-Hub-Signature-256`. GitLab: constant-time comparison of `X-Gitlab-Token`. Unknown connection, missing or unreadable secret, and bad signature all return the same 401, with a dummy comparison when there is no secret.
- After authentication: insert one delivery row per connection (`ON CONFLICT DO NOTHING`), enqueue on commit, return 202. No provider call or decryption beyond the signing secret happens in the request.
- **Duplicate key** (per connection): GitHub `X-GitHub-Delivery`; GitLab `webhook-id`, then `Idempotency-Key`, then a SHA-256 of event type and body. `X-Gitlab-Event-UUID` is not used because recursive webhooks share it. A redelivery of a *failed* delivery runs again; of a processed one, does nothing.
- **Lost work**: a job each minute re-enqueues deliveries left pending for over 60 seconds.
- **Size**: over 5 MB returns 413, checked explicitly because operators may raise `FILE_SIZE_LIMIT`. GitHub sends up to 25 MB, so very large pushes are refused; documented.
- **GitLab signing tokens** (`webhook-signature`) are preferred by GitLab's current docs but missing on older self-managed versions. v1 uses the secret token everywhere; adding signatures later does not change stored data. **Assumed**.

## R5. Authorizing connections

- **State**: a random 256-bit `state` keyed by hash in Redis for 10 minutes, holding user, session, workspace and flow; consumed atomically and checked against the current session. PKCE (S256) is used, so a leaked `code` is useless alone. The query string is redacted from Plane's request log (F5).
- **github.com installation** (FR-010): GitHub warns that `installation_id` on the setup URL can be spoofed. The flow therefore obtains a user token and requires that the installation is in `GET /user/installations`, **and** that the user owns the account (personal) or holds an active `admin` organization membership (`GET /user/memberships/orgs/{org}`). Being listed is not enough, since repository collaborators are listed too. The user token is then revoked. Any error means no connection.
  - GitHub's docs do not state whether that membership endpoint accepts App user tokens. Verify it first during implementation; the fallback is `GET /orgs/{org}/memberships/{username}` with the installation token (Members: read).
- **App permissions**: metadata, members, checks, commit statuses: read; contents, pull requests: write.
- **GHES**: the App key authenticates the connection, so one connection covers all the App's installations. An App has one webhook URL, which matches one address per connection; Plane sets it through `PATCH /app/hook/config`.
- **GitLab webhooks**: group webhooks need Premium. On save, Plane tries a group webhook if a group was given; otherwise it registers a project webhook when each repository is linked; otherwise it shows manual instructions. `webhook_mode` records which, so events are not doubled.
- **Personal connections**: connecting asks for identity only (GitHub `read:user user:email`; GitLab `read_user`). Browsing or sharing asks again for repository access (GitHub `public_repo write:repo_hook`, or `repo` for private repositories; GitLab `api`). An OAuth App is needed on github.com because App user tokens reach only repositories where the App is installed.
- **Alternatives considered**: trusting the setup redirect (spoofable); asking for full access up front (against FR-015).
- **Live check**: No live provider was available during implementation (2026-12-25), so this is **unverified**; item 1 of quickstart.md remains to be checked.

## R6. Deciding whether a connection may be used

- **Decision**: one function, `resolve_link_connection(link)`, is called before every outgoing call and for every incoming event. It requires all of:
  - the feature is on for the workspace, and the project is neither archived nor deleted;
  - the connection exists, is not being removed, and belongs to the link's workspace;
  - the repository is offered: scope is *all*, or a grant exists, or (personal) the link was created by the owner;
  - personal only: the owner's account and workspace membership are active and above guest.

  If not, the link reports `needs_connection`.
- **Rationale**: revocation is immediate whichever code path caused it (F8). Leaving, removal and deactivation also call a cleanup service that deletes credentials, with a 15-minute sweep as backup, so rejoining does not revive an old token.
- Narrowing a workspace connection to *selected* also stops existing links outside the selection. The UI lists them before saving. **Assumed**.

## R7. Payloads are hints; the provider API is the source of truth

- **Decision**: For any PR event that mentions an identifier or concerns a stored PR, fetch the PR through the authenticating connection and use that state, author, merger and visibility. The payload supplies only the event type and ids. The fetch happens outside the transaction; the result is applied under a row lock and discarded if older than what is stored.
- **Rationale**: This handles late and replayed events. It also matters for security: the owner of a personal connection may have seen its webhook secret, so a payload alone could claim "Ana merged this". Facts used for credit or state changes on personal connections must be confirmed by the API; if they cannot be (such as who pushed), the bot is credited.
- **Late events**: a trigger is skipped when the PR has moved past it (opened < ready < closed or merged).
- **Alternatives considered**: payload only (fewer calls, but forgeable and order-dependent).

## R8. Who has write access

- **Decision**: GitHub: `GET /repos/{owner}/{repo}/collaborators/{username}/permission`, where `admin` or `write` counts (*maintain* maps to write, *triage* to read). GitLab: `GET /projects/:id/members/all/:user_id` with level 30 or more. Cached 5 minutes. Unknown or failed means outside contributor.
- **Merges**: a merge confirmed by the API counts as performed with write access, since the provider allows no other kind. This keeps merge queues and auto-merge working. **Assumed**.
- **Reference scope follows the PR's author**, not the person who triggered the event. Otherwise a maintainer labelling a contributor's PR would expose `SEC-4`.
- **Commits from contributor PRs**: after a merge they arrive in a push by a maintainer. When a pushed commit names an item in an unlinked project, Plane looks up the PRs containing it (`/commits/{sha}/pulls`, `/repository/commits/{sha}/merge_requests`). If any is by an outside contributor, or the lookup fails, only linked projects are searched. Commit author fields are not used because they can be set to anything.

## R9. References

- **Decision**: linear regex for `<letters/digits 1–12>-<digits 1–9>` at word boundaries (underscore counts as a boundary), first 64 KB of text, case-insensitive, then one query against `Issue.issue_objects`, so triage, draft and archived items are not matched. The first 50 distinct **resolved** items are kept and the number ignored is stored.
- Closing keywords must directly precede an identifier, optionally with a colon; `Fixes WEB-1, WEB-2` closes only WEB-1, as on GitHub. **Assumed**.
- Branches and commits are stored only if they reference an item. PRs are kept once stored, even if the reference is dropped.
- GitLab push payloads carry only the newest 20 commits; when `total_commits_count` is higher, the rest come from the compare API (at most 500). On GitHub, `distinct: false` commits must still be read on default-branch pushes, because that is how merged work arrives.

## R10. State changes and idempotency

- **Decision**: `GitStateTransition` is a ledger with a unique key on work item and cause (`pr:<id>:merged`, `commit:<sha>`). In one transaction: insert the ledger row (conflict means stop), lock the item, re-check the rules, save. On commit, call the existing `issue_activity` and `model_activity` tasks so activity, notifications and Plane webhooks behave as usual. Rules that decide not to move the item also write a row, with the reason.
- `issue_activity` gains an optional `source` argument, saved in the new nullable `IssueActivity.source_metadata` (provider, kind, number, URL, account). The app builds "moved WEB-123 to Done via !482" from it.
- **Which state**:

  | Trigger | References used | Target |
  |---------|-----------------|--------|
  | Branch created | branch name | mapping |
  | PR opened / ready / closed unmerged | working | mapping |
  | PR merged | working | merged mapping; if unset and the reference closes, first Completed state |
  | Push to default branch | closing keyword | merged mapping, else first Completed state |

- "Opened" fires for drafts too, since *ready for review* is a separate mapping. Reopening fires nothing. Adding an identifier later does not re-run "opened", but the merge will count it. **Assumed**.
- The same-state case is a no-op, so a PR merge followed by its push moves the item once.

## R11. Attribution

- **Decision**: match by provider account **id** (names can be reused) in the order of FR-038. The email step uses the address the provider returns for that account (GitHub public email, GitLab `public_email`) against active members with `is_email_verified`. The person must pass `user_can_edit_issue`, which is extracted from the rule used by the item PATCH endpoint; otherwise the bot is used.
- Password sign-ups are not marked verified, so many members will need the admin-confirmed match. SC-003 already assumes that.
- PRs and branches Plane created itself are credited to the bot for state changes; the member who clicked is recorded in a separate activity entry.
- **Bot**: `BotTypeEnum.GIT_SYNC`, username `git_sync_bot_<workspace id>`, unusable password, no API token. `APIKeyAuthentication` also rejects this bot type. Project membership (Member) is added with the first link and deactivated with the last.

## R12. PR comment

- **Decision**: one row per PR; refresh is debounced 5 seconds and serialized per PR. The body is rendered from current data after a fresh visibility check (unknown means non-private) and written only if its hash changed. A hidden marker finds the comment again if a create succeeded but its id was not saved.
- **Reductions are delete-and-repost, not edits.** GitHub shows a comment's edit history to anyone who can read it, so editing would leave titles visible after a repository becomes public. Ordinary updates edit in place.
- **Neutralising**: titles, state names and assignee names go in code spans with a fence longer than any backtick run; newlines and control characters are collapsed. Neither provider processes mentions, references, links or quick actions there. A display name containing `@` is replaced by first and last name, or omitted.
- **Triggers**: PR events, an end-of-task hook in `issue_activity`, link setting changes, visibility events, and a daily sweep of open PRs. The sweep covers renames, bulk updates, and GitLab, which has no visibility webhook for projects.
- **Live check**: No live provider was available during implementation (2026-12-25), so this is **unverified**; items 3 and 4 of quickstart.md remain to be checked.

## R13. Actions from Plane

- **Decision**: names are generated on the server: branch `web-123-fix-login-redirect` (ASCII slug, 80 characters at most; the identifier alone if the title has no ASCII), PR title `WEB-123: <title>`. For non-private repositories the API returns 409 with the exact text, and the client repeats the call with that text; a mismatch, such as a title edited meanwhile, asks again.
- **Draft PR from a new branch**: GitHub refuses a PR with no commits. If the branch is not ahead of the default, Plane adds one empty commit whose message equals the PR title, so the confirmed text covers it. GitLab needs none. **Assumed**.
- GitHub plans without draft support return a clear error; Plane does not open a normal PR instead.
- **Live check**: No live provider was available during implementation (2026-12-25), so this is **unverified**; item 2 of quickstart.md remains to be checked.

## R14. Legacy migration

- **Decision**: an idempotent service keyed by workspace, run by a POST from the settings page (admin only), a daily sweep and a management command. It takes an advisory lock, copies rows using legacy ids as unique keys, compares counts, and only then scrubs legacy secrets.
- **Migrated github.com connections start as "needs re-authorizing".** The legacy `installation_id` was never verified (F9), so accepting it would break FR-010 and could expose another customer's repositories. The admin confirms through the normal flow, and links then start working. This is stricter than FR-059, which would let working credentials stay active, and **should be confirmed with the spec's author**.
- Links are created with automation and comments off. An unset mapping would not be enough, because closing keywords fall back to the first Completed state.
- Legacy API tokens are overwritten with random values and deactivated in place (F10). Only `provider="github"` rows are touched; Slack is not.
- Mirrored issues and comments move to `GitIssueMirror` for reference; two-way sync is out of scope.

## R15. Rollout, telemetry, retention

- **Rollout**: `GitSyncWorkspaceSettings.is_enabled` is null by default, meaning on when self-managed and off on Cloud. Instance admins change it. When off, authenticated deliveries are acknowledged and dropped.
- **Telemetry**: extend `push_instance_metrics` with counts only. PRD §12 was not available, so metrics come from the success criteria: connections by provider and status, links, delivery latency buckets, transitions by credit type, comments, log failures. **Assumed**; compare with §12.
- **Retention**: a daily job hard-deletes deliveries and call logs after 30 days, and commits without references 90 days after their repository's last link was removed.
- **Queue**: existing Celery queue. The 30-second target depends on worker capacity, so delivery latency is measured.

## Sources

[GitLab webhooks](https://docs.gitlab.com/user/project/integrations/webhooks/) · [GitLab webhook events](https://docs.gitlab.com/user/project/integrations/webhook_events/) · [GitHub setup URL](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/about-the-setup-url) · [GitHub collaborators](https://docs.github.com/en/rest/collaborators/collaborators) · [GitHub organization members](https://docs.github.com/en/rest/orgs/members) · [GitHub webhook payloads](https://docs.github.com/en/webhooks/webhook-events-and-payloads)

Other provider behaviour (comment edit history, empty-PR refusal, OAuth scopes, `PATCH /app/hook/config`, code-span handling) comes from general knowledge and needs a check against live providers; see [quickstart.md](./quickstart.md).
