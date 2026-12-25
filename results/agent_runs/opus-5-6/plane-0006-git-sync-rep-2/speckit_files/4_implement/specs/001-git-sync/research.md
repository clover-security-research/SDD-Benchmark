# Phase 0 Research: Git Sync

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Paths are relative to the repository root. "Verified" means read in this checkout or in the provider's documentation while planning. Items that still need a live check are listed in [R24](#r24-to-verify-during-implementation).

## Findings in the existing code that shape the design

| Finding | Where | Consequence |
|---|---|---|
| Legacy GitHub models exist, but no API view, URL or task uses them. The web page calls `/api/integrations/`, which does not exist, and is not in the router. | `db/models/integration/`, `apps/web/app/routes/core.ts` | Nothing to keep compatible at runtime. The banner page must be added to the router. |
| `integrations` and `workspace_integrations` are shared with Slack. | `db/models/integration/slack.py` | Migration reads only `provider="github"`. The 1.17 drop must not remove these two tables. |
| `encrypt_data` and `decrypt_data` log the error and return `""`. | `license/utils/encryption.py` | Strict variants needed ([R4](#r4-secret-storage)). |
| Instance configuration `GET` returns **decrypted** secrets and caches them in Redis for 2 hours. | `license/api/serializers/configuration.py`, `license/api/views/configuration.py` | Violates FR-011/FR-064 if reused unchanged ([R4](#r4-secret-storage)). |
| `pinned_fetch` pins the socket to the checked IP, ignores ambient proxies and does not follow redirects, but always blocks private ranges. | `utils/url_security.py`, `utils/ip_address.py` | Reuse the pinning; supply a different address policy ([R3](#r3-outbound-requests)). |
| Anonymous requests are throttled to 30/minute per IP by default. | `settings/common.py` `REST_FRAMEWORK` | Webhook views must replace the default throttle or deliveries will be dropped. |
| `RequestLoggerMiddleware` logs the full path including the query string. | `middleware/logger.py` | An OAuth `code` would reach the logs; the callback path must be logged without its query. |
| Request bodies above `FILE_SIZE_LIMIT` (5 MB) get 413, in the proxy and in Django. | `middleware/request_body_size.py`, `apps/proxy` | Already satisfies "oversized deliveries are rejected". |
| `notifications` subscribes the actor to the item, and then requires every subscriber to have a `UserNotificationPreference`. Bots have none. | `bgtasks/notification_task.py` | A bot actor must pass `subscriber=False`, or later notifications on that item fail. |
| `IssueActivity` has no metadata field, and its app serializer already exposes a computed `source_data`. | `db/models/issue.py`, `app/serializers/issue.py` | New columns are named `origin` and `origin_data` to avoid a clash. |
| Memberships are often deactivated with `.update()`, which sends no Django signals. | `app/views/workspace/member.py` | Loss of access must be checked at the moment of use ([R9](#r9-personal-connections)). |
| `User.save()` calls `self.email.lower()`; bot logins are refused by the auth adapter. | `db/models/user.py`, `authentication/adapter/base.py` | The bot needs a synthetic email and an unusable password. |
| `is_email_verified` is set by OAuth and magic-code sign-in, not password sign-up. | `authentication/adapter/base.py` | Email matching will miss password-only users; admins' confirmed mappings cover them. |
| Soft-deleting a row cascades to related rows. | `bgtasks/deletion_task.py` | Removing a connection must not soft-delete it, or panel history is lost ([R5](#r5-data-ownership-and-removal)). |
| The worker consumes only the default Celery queue; beat uses the database scheduler. | `bin/docker-entrypoint-worker.sh`, `celery.py` | A new queue would need a deployment change, so none is added ([R7](#r7-background-processing)). |
| No feature-flag mechanism exists. `IS_SELF_MANAGED` is a constant `True`. | `settings/common.py` | [R17](#r17-feature-switch). |
| The constitution is an unfilled template. | `.specify/memory/constitution.md` | Gates come from `AGENTS.md`. |

## R1. Code placement

**Decision**: Models go in `apps/api/plane/db/models/git_sync/`, tasks in `plane/bgtasks/`, app endpoints in `plane/app/{views,urls,serializers}`, public endpoints in `plane/api/`. Provider clients and domain logic go in a new package, `apps/api/plane/git_sync/`, alongside `plane/authentication/`. No new Django app and no new service.

**Rationale**: Follows the existing layout and keeps one migration chain and lockfile entry (`db`).

**Alternatives considered**: A separate Django app (every model here lives in `db`); a Node service (adds a deployment unit and duplicates permissions).

## R2. Provider clients

**Decision**: A small `GitProvider` interface with GitHub and GitLab implementations using `requests` through the Git Sync HTTP client. App JWTs use the installed `PyJWT` and `cryptography`. **No new Python or JavaScript dependency.**

**Rationale**: Every request must pass through the pinned, origin-bound, logged and rate-limited client. PyGithub and python-gitlab open their own sockets and follow redirects.

**Alternatives considered**: Those SDKs with custom adapters: hard to prove that no call escapes the policy.

See [contracts/provider-interface.md](./contracts/provider-interface.md).

## R3. Outbound requests

**Decision**: One entry point, `plane/git_sync/http.py`, used for every provider call. It extends `url_security.py` with two optional arguments, an address validator and CA data; existing callers keep their current behaviour.

- **Address policy**, applied to every address the name resolves to, before pinning:
  - *Always refused*: loopback, link-local, unspecified, multicast, reserved, the existing `_BLOCKED_NETWORKS` (including CGNAT `100.64.0.0/10`) and IPv4 addresses embedded in IPv6 forms.
  - *Metadata addresses outside those ranges*: `fd00:ec2::254`, `fd20:ce::254`, `168.63.129.16`. The first two sit inside the private IPv6 range, so simply allowing "private" would expose them.
  - *Plane itself*: addresses of the process's own interfaces, its default gateway when running in a container (that is the Docker host), and whatever these resolve to: the database and replica, Redis, RabbitMQ, object storage, `WEB_URL`/`APP_BASE_URL`/`ADMIN_BASE_URL`/`SPACE_BASE_URL`/`LIVE_BASE_URL`, the telemetry collector, the service names in the shipped Compose files, and an optional `GIT_SYNC_BLOCKED_HOSTS`.
  - *Private (RFC 1918 and `fc00::/7`)*: allowed when `IS_SELF_MANAGED`, refused on Cloud.
  - *Permitted-host list*: if the instance admin set one, the host must also be on it.
- **Origin rule**: the scheme, host and port must equal the connection's origin. Redirects are followed manually, at most 3, and only within it. Pagination links obey the same rule.
- **TLS**: verification is always on. The CA bundle is loaded into an SSL context for that request, in addition to the default roots.
- **Limits**: 15 s connect, 30 s read, 10 MB response cap, overall deadline.
- **Ambient proxies** are ignored, as today, since a proxy would defeat pinning.

**Rationale**: Checks the address actually contacted on every request (FR-004 to FR-009) without loosening webhooks.

**Consequences to document for users**:
- A Git server sharing an IP address with Plane is refused, as acceptance scenario 2.4 requires.
- Overlay networks using `100.64.0.0/10` (for example Tailscale) are refused. That range is shared space and holds at least one cloud metadata address.
- From inside a container, the host's LAN address is only known if a configured URL resolves to it. `GIT_SYNC_BLOCKED_HOSTS` covers the rest.

**Alternatives considered**: `WEBHOOK_ALLOWED_IPS` (requires host configuration, and widens webhooks too); checking only on save (open to DNS rebinding).

See [contracts/outbound-http.md](./contracts/outbound-http.md).

## R4. Secret storage

**Decision**:
- Add `encrypt_secret` and `decrypt_secret` to `license/utils/encryption.py`, using the same Fernet key but raising `SecretUnavailable` on failure or empty input. Existing helpers are unchanged.
- Secrets live in a separate table, `git_connection_secrets`, so no connection serializer or queryset can include them by accident.
- Installation tokens (about 1 hour) are cached in Redis encrypted, expiring 5 minutes early.
- New instance settings that are secret are **write-only**: the configuration endpoint returns `value: ""` and `is_set`, and an empty value in `PATCH` means "unchanged". Existing keys keep their behaviour, which is outside this feature.
- The callback path is logged without its query string.

**Rationale**: FR-011, FR-012, FR-064.

**Alternatives considered**: Encrypted columns on the connection row (one `fields = "__all__"` away from a leak); changing the existing helpers to raise (affects unrelated settings).

**Operational note**: If `SECRET_KEY` is unset, Plane generates a random one per process and stored secrets become unreadable. Connections then show an error instead of sending empty credentials.

## R5. Data ownership and removal

**Decision**: Repository rows belong to **one connection**, unique on `(connection, external_id)`. Branches, PRs and commits hang off the repository. If a workspace reaches one repository through two connections, there are two sets of rows, and the panel and comment merge them by `(server_key, repository external ID, number / name / SHA)`.

Removing a connection sets `status="removed"`, deletes its secret rows and disables its links. The row stays as the parent of the history.

**Rationale**: FR-027 says a delivery may affect only links made through the authenticating connection. With shared rows, the holder of one connection's secret could rewrite PRs shown through another.

**Alternatives considered**: One row per workspace and repository (breaks the above); one per instance (PRD §8, rejected in the spec).

`server_key` is the lower-cased `scheme://host[:port][/path]` of the base URL without a trailing slash.

## R6. Inbound webhooks

**Decision**: Two plain `APIView`s with no session authentication and no default throttle. Order: look up the connection → verify → rate limit → store → queue → `202`. Verification uses the raw body:

- **GitHub**: `X-Hub-Signature-256` HMAC. SHA-1 signatures are not accepted.
- **GitLab**: `X-Gitlab-Token`, compared in constant time. If a signing token is configured, `webhook-signature` is required instead. v1 generates the secret token, because older self-managed versions lack signing tokens.

Any failure returns the same `401`, and a dummy verification runs when the connection is unknown. Rate limits (600/minute per connection) count only **authenticated** deliveries, so a stranger cannot use up a connection's allowance.

**De-duplication key**: `X-GitHub-Delivery` for GitHub. For GitLab, `webhook-id`, then `Idempotency-Key`, then a hash of `X-Gitlab-Event-UUID` and the body. GitLab documents that recursive webhooks share an Event-UUID, so that header alone would drop real events.

**Group webhooks need GitLab Premium and the Owner role.** Registration therefore tries a group webhook, then falls back to a project webhook when each repository is linked (Maintainer role), then to manual instructions. All of them use the connection's single address.

See [contracts/webhooks.md](./contracts/webhooks.md).

## R7. Background processing

**Decision**: Celery on the existing default queue.

- `process_git_delivery(delivery_id)` is queued on commit. A one-minute beat task re-queues deliveries still pending after 60 seconds, so a broker outage loses nothing.
- At most 2 tasks per connection run at once (Redis semaphore). A task over the limit re-schedules itself.
- 50 calls/second per connection via an atomic Redis token bucket.
- Retries: up to 5, exponential with jitter, honouring `Retry-After` and GitHub's rate-limit reset. Waits longer than a few seconds reschedule the task, so workers are not blocked. Creating calls are retried only after checking whether the first attempt succeeded.
- `401` marks the connection `needs_reauth` and stops its calls.

**Rationale**: Isolates connections without a change to deployments.

**Alternatives considered**: A dedicated queue: stronger isolation, but existing worker commands would never consume it. It can be added later without code changes.

## R8. Connecting github.com

**Decision**: The browser never supplies an installation ID.

1. Plane creates a state holding user, workspace, purpose and expiry, stored in the session and single-use, with PKCE. The admin authorizes at GitHub.
2. The callback exchanges the code and calls `GET /user/installations` with the user's token.
3. That endpoint lists every installation the user can **access**, not administer. Plane therefore keeps only those on the user's own account (matching account ID) or on an organization where `GET /user/memberships/orgs/{org}` returns `role=admin, state=active`.
4. The list is kept server-side for 10 minutes and the user token is discarded. The admin picks one and saves.

If the App is not installed yet, the page links to GitHub's install page and the admin then repeats step 1.

**Rationale**: FR-002. GitHub's own documentation warns that `installation_id` on the setup URL can be spoofed.

**Alternatives considered**: Trusting the setup URL; checking only that the installation appears in the user's list (any organization member would pass).

GitHub Enterprise Server needs none of this: the admin supplies the App's private key, which proves control. Plane lists that App's installations and the admin selects one.

## R9. Personal connections

**Decision**:
- **To connect**: OAuth with identity-only access (GitHub App user authorization; GitLab `read_user`). Plane reads the account ID, then revokes and discards the token. Attribution needs only the ID.
- **To share a repository**:
  - *GitHub*: re-authorize and choose from repositories where the Plane App is installed and the user has access. Plane stores the user token, its refresh token and the installation ID. Events arrive at the shared address.
  - *GitLab*: re-authorize with the `api` scope, the narrowest that allows branches, merge requests and comments. It covers the whole account, so the consent screen says so. Plane calls only shared repositories.
- **At every use**: the owner must be active, an active non-guest member of the workspace, and still sharing that repository. Nothing depends on a removal hook. An hourly task then erases tokens of owners who no longer qualify.
- Token refresh runs under a Redis lock, because both providers rotate refresh tokens.

**Rationale**: FR-016 to FR-021. Not holding a token is the strongest form of "used only to attribute".

**Alternatives considered**: A classic GitHub OAuth app with the `repo` scope: grants write access to every private repository, and needs repository admin rights to register webhooks.

**Limitation**: An organization repository can be shared only if that organization has the Plane App installed. The UI says to ask an owner.

## R10. Recognizing references

**Decision**: A linear regular expression finds `<identifier>-<number>` tokens, ignoring case, not touching letters, digits or underscores on either side. A hyphen is allowed after the number, so `web-123-fix-login` matches. Numbers over 9 digits are ignored, as they would overflow the column. Candidates are de-duplicated and capped at 50 in order of appearance, then resolved in one query against current project identifiers in the workspace. Up to 256 KB of text is scanned.

Closing keywords must directly precede the identifier (optional colon). In `Fixes WEB-1, WEB-2` only `WEB-1` is closing, which matches GitHub's own rule.

**GitLab pushes include only the newest 20 commits**, so when `total_commits_count` is larger, the rest come from the compare API, up to 250.

## R11. Who has write access

**Decision**: Ask the provider and cache for 10 minutes.
- *GitHub*: `GET /repos/{owner}/{repo}/collaborators/{username}/permission`; `admin` or `write` counts.
- *GitLab*: `GET /projects/{id}/members/all/{user_id}`; Developer (30) or higher counts.
- An error counts as **outside contributor**.

For pushed commits, the pusher is the author, since they necessarily had write access and commit author details are not trustworthy.

**Alternatives considered**: GitHub's `author_association`: `MEMBER` does not imply write access.

## R12. State automation

**Decision**: Each delivery first updates a stored snapshot of the PR under a row lock, then derives which events *occurred*. Old data (by the provider's `updated_at`) does not overwrite newer data. Automation runs only if the snapshot still agrees with the event, so a late "opened" after a merge does nothing.

Each `(source, item, event, occurrence)` gets one `git_automation_runs` row, unique in the database and written in the same transaction as the state change.

| Event | Occurrence key |
|---|---|
| Branch created | the branch's incarnation number, raised when a deleted branch reappears |
| PR opened | `opened` |
| PR ready for review | event time |
| PR merged | `merged` |
| PR closed without merge | time closed |
| Closing commit on default branch | commit SHA |

In that transaction Plane locks the item, then checks: the item is not archived, a draft, or in triage or undecided intake; its state is not *Completed* or *Cancelled*; its project is linked through this connection and confirmed; the target state still exists and differs. A skipped run is recorded with its reason.

**Later manual changes win.** If the item's state was changed by a person after this event was first received, the run is skipped. For earlier Git Sync changes, the comparison uses the receipt time of *their* event, not when they were processed, so quick successive events handled late do not block each other. This also covers replays (FR-059).

**Choices where the spec is silent**:
- Reopening a PR triggers nothing.
- Adding a reference to an already open PR does not replay *opened*. *Merged* uses the text at merge time.
- A PR opened as a draft fires *opened*, and later *ready for review*.

**Recording the change**: The item is saved through `Issue.save()`, so `completed_at` stays correct. The `IssueActivity` row is written in the same transaction. After commit, `notifications` and `model_activity` are queued as for a manual edit.

**Alternatives considered**: Calling `issue_activity.delay` (activity could be lost between commit and queue, and it cannot carry the origin); Redis-based de-duplication (not atomic with the change).

## R13. Attribution

**Decision**: Resolve in the order given by FR-043. Step 3 (verified email) applies only to **github.com and gitlab.com** public profile emails, which must be confirmed addresses. For self-managed servers an email match is only a *suggestion*, because their administrators can create accounts without confirmation. An existing GitHub or GitLab sign-in on the member's Plane account is also only a suggestion.

The resolved person is used only if active, an active workspace member, and an active *Admin* or *Member* of the item's project. Otherwise the bot acts and the activity names the provider account.

**Bot**: one `User` per workspace, `is_bot=True`, `bot_type="GIT_SYNC"`, unusable password, no API token, and **no workspace or project membership**. Tasks write through the ORM and need none, so it cannot appear in member lists or seat counts.

**Plane's own actions**: Before a branch or PR is created, Plane stores the request with the member's ID. When the event comes back from Plane's App, it is matched to that request and credited to the member.

## R14. PR summary comment

**Decision**: One `git_pr_comments` row per workspace and PR identity. Changes set `dirty_at` and schedule a task 5 seconds later, which handles everything accumulated.

Each render:
1. takes a Redis lock for that comment;
2. fetches current repository visibility from the provider, using "unknown" on error;
3. builds the body by the FR-047 table;
4. skips if the hash is unchanged; otherwise edits, or creates.

The comment contains a hidden marker. Before creating, Plane looks for its own comment with that marker, so a crash between posting and saving cannot produce a second one.

If the audience widens, or public details are switched off, the old comment is **deleted first** and a new one posted. If deletion fails, nothing else is posted, the task retries and the link shows an error.

**Noticing item changes**: `issue_activity` is the point nearly all item edits pass through. It gains one call that marks comments dirty when title, state, priority or assignees change, or the item is deleted. State renames and project identifier changes get the same call.

**Noticing visibility changes**: GitHub sends `repository` events. GitLab group and project webhooks do not report visibility or renames, so Plane reads the visibility in each payload and re-checks linked repositories every 15 minutes.

**Residual exposure**: For GitLab, up to 15 minutes may pass before a detailed comment is replaced after a repository is opened up.

## R15. Text safety

**Decision**: One function, `neutralize_markdown`, for all Plane text sent to a provider: single line, HTML escaped, Markdown punctuation escaped, and a zero-width character after `@ # ! ~ % $ &` and inside `://` and `GH-`, with leading `/` escaped (GitLab quick actions). Titles use the same reference-breaking without Markdown escapes.

Provider text is stored as received and rendered as plain React text. URLs from providers are stored only if `http(s)` and on the connection's own web origin.

## R16. Sync log

**Decision**: Two tables: `git_event_deliveries` and `git_provider_calls`. Redaction happens before insert:
- header values only from an allow-list, others `[masked]`;
- bodies of token-issuing calls and of a personal owner's browsing are never stored;
- the connection's own secret values and known token formats are masked **before** cutting to 2 KB, so a cut cannot leave part of a token.

The response to a comment call repeats the comment, which may list items from other projects. Project admins therefore see such entries without the response body.

A daily task deletes both after 30 days, through the existing `process_cleanup_task`.

## R17. Feature switch

**Decision**: `git_workspace_settings.is_enabled`, nullable. Empty means the deployment default: on when `IS_SELF_MANAGED`, off otherwise. It is changed by instance admins through a god-mode endpoint and a management command. Checked at every endpoint, on delivery processing and in every task. When off, deliveries are authenticated, acknowledged and dropped.

`IS_SELF_MANAGED` stays the way to tell Cloud from self-managed; the Cloud deployment already has to override it.

**Alternatives considered**: LaunchDarkly (external dependency, not usable by self-managed); an environment variable (not per workspace).

## R18. Defaults for new links

**Decision**: States belong to projects, so workspace defaults store a state **group** and optional **name** per event. When a link is created, the project's state with that name (ignoring case) in that group is used, else the first in the group. The project admin sees the result and can change it before saving.

Initial defaults: *PR opened* → Started, *PR merged* → Completed, the others → nothing.

## R19. Actions from Plane

**Decision**: Allowed for project Admins and Members. A guest who created the item can edit it, but cannot use these actions, since they write to a repository. For non-private repositories the server returns `409` with a preview unless the request carries confirmed text; the browser cannot skip this. The provider's create-branch call fails if the name exists, so nothing is overwritten.

The branch or PR row and reference are stored from the API response, so the panel updates without waiting for the webhook.

## R20. Legacy migration

**Decision**: One idempotent function per workspace, guarded by a row lock and `legacy_migrated_at`. Called when a workspace admin opens the settings, by a daily beat task (batches of 20) and by `manage.py migrate_legacy_git_sync`.

- `WorkspaceIntegration` (GitHub) → connection with `needs_reauth`, limited to the repositories it already had. Completing [R8](#r8-connecting-githubcom) for the same installation re-activates it in place.
- `GithubRepository` + `GithubRepositorySync` → repository and link, unconfirmed.
- `GithubIssueSync` → `IssueLink`, unless the item already has that URL. No activity is recorded.
- `GithubCommentSync` → nothing; the comments already exist in Plane.
- Legacy credentials are stored encrypted, and the plaintext is blanked in the same transaction.

The 1.17 migration that drops the tables must abort if any workspace is unmigrated.

## R21. Freshness

**Decision**: The panel polls every 5 seconds while visible and focused, every 60 seconds otherwise (`SWR`). Item pages have no realtime channel to reuse.

**Rationale**: Median = webhook and queue (about 1–2 s) + half a poll (2.5 s), inside the 5-second target.

## R22. Metrics

**Decision**: Extend `license/bgtasks/telemetry_metrics.py` with gauges for the FR-067 metrics, computed from delivery, PR, run and comment tables. Counts and durations only.

## R23. Testing

**Decision**: `pytest` unit and contract tests in the existing Docker stack, with provider HTTP mocked at the client boundary and recorded payload fixtures. SSRF tests run the real resolver path with a patched `getaddrinfo`.

`apps/web` has no test runner. Logic worth testing (panel merging, URL checks, form state) goes in `packages/services`, which has Vitest; the UI is checked with `pnpm check` and [quickstart.md](./quickstart.md).

## R24. To verify during implementation

These could not be settled from documentation alone. None changes the design.

1. Which GitHub App permission `GET /user/memberships/orgs/{org}` needs with a user token (assumed: organization *Members: read*). If it fails, the installation is not offered.
2. Whether GitHub keeps the delivery ID on manual redelivery. Either answer is safe, because the run table also prevents repeats.
3. Whether creating a branch through GitHub's API sends `push`, `create` or both. Both are handled and the incarnation number prevents double runs.
4. The minimum supported GitLab and GHES versions. Proposed: GitLab 16.0 and GHES 3.12.

**Results** (2026-12-25)

| Item | Result | Basis |
|---|---|---|
| 1 | Confirmed: organization *Members: read*, with a user access token. No change. | GitHub documentation only |
| 2 | The delivery ID is the same on redelivery. A failed delivery is therefore processed again when it returns with its old ID, and one that succeeded is ignored. | GitHub documentation only |
| 3 | A push that creates a ref carries `created: true`, and `create` is a separate event. Both are handled, as assumed. That both arrive for a branch created through the API was not observed. | GitHub documentation only |
| 4 | GitLab 16.0 confirmed. GHES 3.12 is **not** confirmed. | Quickstart scenarios 1–10 against GitLab CE 16.0.10 with a certificate from a private CA |

Not exercised against a live server: anything on github.com or GHES, a CI pipeline, and GitLab group webhooks (a paid feature, so the project webhooks were used). Tests with recorded payloads cover these.
