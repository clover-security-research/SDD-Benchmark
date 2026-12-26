# Research: Git Sync

Phase 0 output for [plan.md](./plan.md). Each entry resolves an unknown from the Technical Context or a design choice the spec leaves to planning. Paths are relative to the repository root.

## A. What the repository already provides

| Finding | Where | Consequence |
|---|---|---|
| Outbound requests are pinned to a validated IP, without proxies or automatic redirects | `apps/api/plane/utils/url_security.py` | Reuse the pinning (R1). It blocks all private addresses, hard-codes `verify=True`, and has no credential handling on redirects, so it needs extension. |
| `encrypt_data` / `decrypt_data` return `""` on failure | `plane/license/utils/encryption.py` | Cannot be used directly: FR-004 needs saving to fail (R3). |
| `InstanceConfigurationSerializer` returns **decrypted** secrets to instance admins, and the response is cached for 2 hours | `plane/license/api/serializers/configuration.py`, `api/views/configuration.py` | Violates FR-004/FR-066 for Git Sync keys (R4). |
| Request bodies are limited to `FILE_SIZE_LIMIT` (5 MB) by Django, two middlewares and Caddy | `settings/common.py`, `middleware/request_body_size.py`, `middleware/logger.py`, `apps/proxy/Caddyfile*.ce` | 25 MB events would be refused (R6). |
| DRF applies `AnonRateThrottle` at 30/minute by default | `settings/common.py` | A DRF webhook receiver would drop events (R6). |
| `RequestLoggerMiddleware` and Gunicorn log full URLs including the query | `middleware/logger.py`, `bin/docker-entrypoint-api.sh` | OAuth codes must not arrive in an API query string (R5). |
| Soft delete cascades by calling `save()` on children, not `delete()`, and rows stay for 60 days | `plane/bgtasks/deletion_task.py`, `plane/db/mixins.py` | Secrets need their own hard-deleted table (R3). |
| Members are deactivated through `save()`, `bulk_update()` and `queryset.update()` | `app/views/workspace/member.py`, `app/views/user/base.py` | Signals are not reliable; ownership is checked at each use (R9). |
| `notifications` calls `UserNotificationPreference.objects.get()` for every subscriber; bots have none | `plane/bgtasks/notification_task.py` | The bot must never become a subscriber, or all notifications for that item fail (R13). |
| `IssueActivity` has no metadata field | `plane/db/models/issue.py` | A nullable `source` field is needed for FR-055 (R13). |
| No backend endpoint serves the legacy integration, and its page is not in `app/routes/core.ts` | `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx` | The legacy page must be re-registered as a read-only view with a new endpoint (R16). |
| No feature-flag service; `IS_SELF_MANAGED = True` | `settings/common.py` | R15. |
| Celery uses one queue; tasks are only registered if imported | `plane/celery.py`, `CELERY_IMPORTS` | New task modules must be added to `CELERY_IMPORTS`. |
| `apps/web` and `packages/utils` have no test runner; `packages/services` has Vitest | `package.json` files | Testable frontend logic goes in `packages/services` (R18). |

## B. Decisions

### R1. Outbound HTTP and address policy (FR-007 to FR-012)

**Decision**: One client, `plane/utils/git_sync/http.py`, makes every provider call. Extend `url_security.py` with optional arguments (address validator, SSL context), keeping current behaviour as the default for webhooks and link unfurling. The client owns the redirect loop.

- **Every deployment** refuses: loopback, unspecified, link-local, multicast and reserved addresses; metadata addresses outside link-local (`fd00:ec2::254`, `fd20:ce::254`, `100.100.100.200`, `192.0.0.192`, `168.63.129.16`); IPv6 transition forms are judged by their embedded IPv4 address.
- **Self-managed** otherwise allows RFC 1918, `fc00::/7` and `100.64.0.0/10`. **Cloud** (`IS_SELF_MANAGED = False`) allows only publicly routable addresses and `https`.
- **Plane's own services** are refused on every deployment:
  - the process's own interface addresses, and addresses of Plane's container names (`plane-db`, `plane-redis`, `plane-mq`, `plane-minio`, `api`, `worker`, `beat-worker`, `web`, `admin`, `space`, `live`, `proxy`): whole address;
  - endpoints read from settings (database, replica, Redis, RabbitMQ, object storage): the configured port plus known companion ports of these services (5432, 6432, 6379, 26379, 5671, 5672, 15672, 25672, 9000, 9001, 9090).
  - Port-level rules for configured endpoints let a GitLab that shares a host with an external database keep working. The list is resolved again at most every 30 seconds.
- `WEB_URL` is not on the list: Plane and GitLab often share one ingress address, and it is a public front, not an internal service.
- The check covers the resolved address of every hop, and the connection is pinned to it.
- `Authorization` and `PRIVATE-TOKEN` are sent only when scheme, host and port equal the connection's base URL. Redirects are followed for `GET`/`HEAD` only, up to 5; a redirected write is an error. Pagination links must have the base URL's origin.
- A write is not retried on a second resolved address after bytes may have been sent.
- A CA bundle is loaded into an `SSLContext` for that connection only, in addition to the default roots. Certificate checks cannot be turned off. Upload accepts PEM certificates only, up to 256 KB, and rejects private keys.
- Limits: connect 5 s, read 15 s, response 10 MB.

**Rationale**: Any user who can create a workspace becomes its admin, and *Test connection* displays responses. Checking on save alone allows DNS rebinding.

**Alternatives**: `WEBHOOK_ALLOWED_IPS` (a host change, breaks FR-007); blocking the whole Docker subnet (blocks legitimate LAN hosts in other setups); an egress proxy (new infrastructure). Outbound corporate proxies are not supported in v1, as with existing webhooks.

### R2. Provider integration

**Decision**: Two adapters, GitHub and GitLab, behind one interface ([provider-adapter.md](./contracts/provider-adapter.md)), written on `requests`, `PyJWT` and `cryptography`, which are already pinned. No new dependency.

**Rationale**: PyGithub and python-gitlab open their own connections, which would bypass R1 and the sync log.

### R3. Credential storage (FR-004, FR-005, FR-016)

**Decision**: Secrets live in `GitConnectionSecret`, one row per connection, never referenced by a serializer. A strict wrapper in `plane/utils/git_sync/crypto.py` uses the existing Fernet key derivation, caches the derived key, and raises on any failure.

- The table has no `deleted_at`, so rows are always hard-deleted. `GitConnection.save()` deletes the row in the same transaction when `deleted_at` becomes set, which covers direct deletion and the workspace cascade.
- The secret row records the origin it was saved for. The HTTP client compares it before each use, so a changed base URL fails closed even if a view misses the check.
- Installation tokens are cached in Redis encrypted, and expire 5 minutes before the token does. OAuth refresh takes a row lock because GitLab rotates refresh tokens.
- If decryption fails (for example, `SECRET_KEY` changed), the connection becomes *Needs re-authorization*.

**Alternatives**: encrypted columns on `GitConnection` (one `fields = "__all__"` away from exposure, kept 60 days after soft delete); an external vault (new infrastructure).

### R4. Instance settings (FR-011, FR-066)

**Decision**: Add keys to `instance_config_variables/core.py` in category `GIT_SYNC` and an admin page. Secret keys are listed in `WRITE_ONLY_KEYS`: the serializer returns an empty value and `is_set`; a blank value in `PATCH` leaves the secret unchanged; `null` clears it; encryption failure returns an error.

Keys: `IS_GIT_SYNC_ENABLED`, `GIT_SYNC_SELF_MANAGED_MODE` (`any`, `allowlist`, `off`), `GIT_SYNC_ALLOWED_HOSTS`, `GIT_SYNC_GITHUB_APP_ID`, `_APP_SLUG`, `_APP_CLIENT_ID`, `_APP_CLIENT_SECRET`\*, `_APP_PRIVATE_KEY`\*, `_APP_WEBHOOK_SECRET`\*, and for personal connections `GIT_SYNC_{GITHUB,GITLAB}_OAUTH_HOST`, `_OAUTH_CLIENT_ID`, `_OAUTH_CLIENT_SECRET`\* (\* write-only). Host restrictions are checked on save, on test and on every call.

These are separate from the sign-in keys (`GITHUB_CLIENT_ID` and others), so configuring Git Sync does not change login. Sign-in keys keep their current behaviour.

### R5. OAuth and proof of installation ownership (FR-003, FR-017, FR-018)

**Decision**: All browser authorizations use one flow. `POST .../oauth/start/` stores a random state, PKCE verifier, purpose, workspace and user ID in the session. The provider redirects to a web page, `/git-sync/callback`, which removes the query from history and sends code and state in a `POST` body. The state is compared in constant time, removed on first use, and expires after 10 minutes.

**GitHub installation**: `installation_id` from the browser is only a hint. With a user access token for the App, Plane:
1. finds the installation in `GET /user/installations`;
2. for a personal account, requires the installation account ID to equal the user's ID;
3. for an organization, requires `GET /user/memberships/orgs/{org}` to return `state: active`, `role: admin`.

The user token is then discarded. Any failure refuses the attachment.

**Rationale**: GitHub warns that the setup URL can be called with a spoofed `installation_id`. Its suggested check is not enough for FR-003: `/user/installations` also lists installations the user can merely *read* through one repository. Step 3 needs the App's *Members: read* permission, confirmed for user access tokens.

**Consequence**: someone who installed the App only on repositories they administer, without being an organization owner, must ask an owner.

**GitHub Enterprise Server** needs no such step: the admin supplies the App's private key, which proves control. Plane lists `GET /app/installations` and the admin picks one.

**Personal scopes**: GitHub `read:user user:email`, then `repo` on the first share; GitLab `read_user`, then `api`. The second authorization must return the same account ID. `repo` covers all of the owner's repositories because GitHub OAuth has nothing narrower, so the restriction to shared repositories is enforced by Plane (R9). Tokens are revoked at the provider, best effort, on removal.

### R6. Receiving events (FR-014, FR-029 to FR-033)

**Decision**: A plain Django view, not DRF, at `/api/git-sync/webhooks/<connection_id>/` and `/api/git-sync/webhooks/github-app/`. Order: size check, authenticate, deduplicate, mask, store, acknowledge, queue. See [webhooks.md](./contracts/webhooks.md).

- Body-reading middlewares skip this prefix. The view reads the stream itself with a 25 MiB limit, so chunked requests are limited too.
- Both Caddyfiles get two exclusive matchers (webhook prefix 25 MiB, everything else `FILE_SIZE_LIMIT`), because nested limits apply the smaller one. The proxy image ships with the release, so hosts need no change. Operators with their own proxy need a documented setting.
- Task arguments contain the delivery ID only, never the payload, so nothing sensitive enters RabbitMQ.
- **Installation fan-out**: an App event is stored once per active connection that uses the authenticated installation, each processed in its own workspace.

**GitHub** authenticates with `X-Hub-Signature-256` over the raw body. A redelivery keeps the same `X-GitHub-Delivery`.

**GitLab** supports two methods. GitLab 19.1 and later offers a signing token: HMAC-SHA256 over `{webhook-id}.{webhook-timestamp}.{body}`, sent in `webhook-signature`. Earlier versions send a shared secret in `X-Gitlab-Token`. Plane uses signing when `GET /version` reports 19.1 or later and stores the mode, so a request with only the weaker header is refused on a signing connection. Timestamps more than 5 minutes off are refused. Delivery ID: `webhook-id`, then `Idempotency-Key`, then `X-Gitlab-Event-UUID` combined with `X-Gitlab-Webhook-UUID`, then a hash of event and body.

**Failure behaviour**: GitLab disables a hook permanently after 40 consecutive failures. The reconciliation task checks registered hooks and re-enables them with a test event.

### R7. Webhook registration

**Decision**: On save, try a group hook for GitLab group accounts (paid tiers). Otherwise create a project hook when a repository is linked. GitHub personal connections create a repository hook on share. For GitHub Enterprise Server, set the App's hook through `PATCH /app/hook/config` only if it has no URL; otherwise show instructions. `GitWebhookRegistration` records hooks so they can be checked and removed.

A personal connection's secret is never displayed. If Plane cannot register the hook, the link explains that a workspace connection is needed. This prevents a member from forging events for a repository the workspace also links another way.

GitLab blocks webhooks to private addresses by default; the instructions explain the GitLab admin setting. This is a change on GitLab, not on the Plane host.

### R8. Processing, ordering and idempotency (FR-032, FR-043, FR-062)

**Decision**: `GitWebhookDelivery` works as an inbox. The task claims a row with a lease, calls the provider first, then applies all database changes in one short transaction holding a lock on the `GitRepository` row. Failures retry with backoff (5 attempts); a one-minute sweep picks up lost work.

Four protections, each for a different case:

| Case | Protection |
|---|---|
| Same delivery again | Unique `(connection, delivery_id)`. A redelivery of a *failed* one is queued again. |
| Older event arrives late | Compare the provider's `updated_at` with the stored value; older events never overwrite. When equal but conflicting, fetch the current PR. |
| Same event through two connections, or replay | `GitAutomationRecord`, unique per link, item, trigger and occurrence, inserted with the state change. It is per link because each connection may only affect its own links (FR-030). |
| Someone moved the item after the event was received | Compare the item's last state activity with the delivery's original `received_at`; a later change wins. |

### R9. Personal connections (FR-019 to FR-022)

**Decision**: `get_usable_connection()` is the only way to obtain a client. For a personal connection it checks at every call that the owner is active, has an active membership at Member or above, and that `GitSharedRepository` exists for the target repository. Failure stops use at once. Views that deactivate members also queue erasure, and a five-minute sweep covers every other path.

### R10. Recognizing identifiers (FR-034 to FR-036, FR-040, FR-042)

**Decision**: Find candidates with one linear regular expression, then look up existing projects and items in the workspace. Rules:
- text: not preceded by a word character or `-`, and the number not followed by a word character;
- branch names: `-` and `_` also count as separators, so `fix-web-123-login` matches WEB-123;
- closing keywords: keyword, optional `:`, whitespace, identifier. Each identifier needs its own keyword;
- input is capped at 1 MB per field; the first 50 distinct existing items are kept, in the order branch, title, description.

Because only existing items match, `UTF-8` is ignored without a list of exceptions.

### R11. Trusted participants (FR-035, FR-041)

**Decision**: Trusted means matched to an active workspace member, or write access reported by the provider: GitHub `GET /repos/{owner}/{repo}/collaborators/{username}/permission` returning `admin` or `write`; GitLab `GET /projects/:id/members/all/:user_id` with access level 30 or more. Results are cached for 5 minutes per connection. If the check fails, the account is treated as untrusted and the delivery is retried. The payload's `author_association` is not used.

### R12. Attribution (FR-051 to FR-054)

**Decision**: Follow the spec's order. The third step, matching by verified email, uses only values that the provider documents as verified:
- GitLab: `public_email` (must already be verified to be set), or `email` with `confirmed_at` when an administrator token returns them;
- GitHub: `organizationVerifiedDomainEmails` through GraphQL, where the organization and permissions allow it. If unavailable, this step yields nothing.

The Plane account must also have `is_email_verified`. Otherwise a member could register a colleague's address and be credited with their work. Password sign-ups are often unverified, so in those cases the match becomes a suggestion for an admin. Commit emails also only create suggestions.

**To confirm in implementation**: the App permission needed for the GraphQL field. The design does not depend on it: admin confirmation is the main route to SC-004.

### R13. Changing state and recording it (FR-054 to FR-056)

**Decision**: Lock the item, re-check group, archive status, mapping and permission, save through `Issue.save()` (which maintains `completed_at`), then on commit call the existing `issue_activity` and `model_activity` tasks, so notifications and outgoing webhooks behave as for a manual change.

- `issue_activity` gets a separate `source` argument, stored in a new nullable JSON field `IssueActivity.source`. It is not read from `requested_data`, which contains user input and could be forged.
- "Can edit" is the rule used by the work item `PATCH` endpoint: project Admin or Member, or the item's creator, with an active membership.
- The bot is a `User` with `is_bot=True`, `bot_type="GIT_SYNC"`, an unusable password and no API token; the existing login code already refuses bots. It is a workspace and project Member (15), the lowest role that can edit items. It acts with `subscriber=False`.

### R14. Summary comment (FR-044 to FR-050)

**Decision**: See [summary-comment.md](./contracts/summary-comment.md). Main points:
- Plane text is placed in inline code spans with a fence longer than any backtick run inside. Escaping `@` as an HTML entity is not sufficient, because providers look for mentions after decoding entities. Mentions and commands are not processed in code spans.
- Refresh is triggered at the end of `issue_activity`, the one task that all item changes pass through, for changes to title, state, priority or assignees. A sweep covers the rest (display names, project identifiers).
- Refreshes are combined for 5 seconds. Visibility is read from the provider before each write.
- GitLab sends no project-level event when visibility changes, so an hourly task checks repositories that have published details on open PRs. GitHub's `repository` event triggers it at once.

### R15. Per-workspace switch (FR-065)

**Decision**: `is_git_sync_enabled(workspace)` is the only check. It returns the workspace override if set, otherwise `IS_GIT_SYNC_ENABLED`, which defaults to on for self-managed and off for Cloud. A management command, `git_sync_workspace enable|disable|status <slug>`, sets the override. A flag service can replace the function body later. The check runs in views (404), the receiver, every task and before every provider write.

### R16. Legacy migration (FR-067 to FR-069)

**Decision**: An idempotent service, `plane/utils/git_sync/legacy.py`, is called when an admin first opens settings and by a daily task plus the command `migrate_legacy_github`. It takes a lock per workspace, and copied rows store the legacy ID under a unique constraint. It is not a Django data migration, because it verifies credentials over the network and must be repeatable.

| Legacy | Becomes |
|---|---|
| `WorkspaceIntegration` (github) | `GitConnection` |
| `GithubRepository`, `GithubRepositorySync` | `GitRepository`, `GitRepositoryLink` with automation, comments and publishing off |
| `GithubIssueSync` | `IssueLink`, unless the item already has that URL |
| `GithubCommentSync` | `external_source` / `external_id` on the existing `IssueComment` |

- **Migrated github.com connections start as *Needs re-authorization*.** The legacy installation ID came from the browser and was never proven, so trusting it would carry over the weakness FR-003 removes. One click runs R5. Until then the connection processes no events.
- Legacy credentials are encrypted on copy, and erased from the old rows once the new row has been read back and decrypted. The integration's bot API token is deactivated.
- The 1.17 migration that drops the tables must abort if unmigrated rows remain. It is not part of this feature's code.

### R17. Sync log and masking (FR-059 to FR-063)

**Decision**: `GitSyncLog` rows are written by the HTTP client and the receiver only, after masking.
- Headers: an allow-list keeps values; all others show the name with `[masked]`.
- URLs: user info removed, sensitive query parameters masked.
- Bodies: the connection's known secrets, then known token formats, then sensitive JSON keys.
- Token-issuing calls store no response body.
- Personal connection calls for unshared repositories are stored without path or body.
- Responses to summary comment calls echo the comment, which may describe other projects' items, so these bodies are visible to workspace admins only. Delivery outcomes are stored per project and filtered on read.
- Exceptions from this code carry a code and a safe message, never a body or headers, so `log_exception` cannot leak them.

### R18. Frontend

**Decision**: Follow existing patterns: MobX store in `apps/web/store/git-sync/`, services in `packages/services/src/git-sync/`, types in `packages/types`, one new i18n namespace `git-sync` in all 22 locales (use the `translate` skill). `packages/services` has Vitest, so branching logic (status text, form rules such as "base URL changed, credential required") goes there as pure functions with tests. Adding a runner to `apps/web` is outside this feature.

Personal connections belong to a workspace, but profile settings do not, so that page lists the user's workspaces.

### R19. Repository browser (FR-025)

**Decision**: GitLab search uses the provider. GitHub installations have no search, so Plane loads up to 5,000 repositories (100 per page, 5 parallel requests), caches the list for 5 minutes per connection, and filters it. The response includes `is_truncated`.

### R20. CI status

**Decision**: One of `pending`, `running`, `success`, `failed`, `canceled`, `none` per PR head commit. GitLab: the MR's pipeline events. GitHub: `check_suite` and `status` events trigger a read of both check runs and the combined status, since neither includes the other. Reads are combined for 5 seconds, and results for an outdated head commit are discarded.

## C. Sources

- GitHub: [setup URL](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/about-the-setup-url), [installations](https://docs.github.com/en/rest/apps/installations), [organization members](https://docs.github.com/en/rest/orgs/members), [App permissions](https://docs.github.com/en/rest/authentication/permissions-required-for-github-apps), [collaborators](https://docs.github.com/en/rest/collaborators/collaborators), [webhook practices](https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks), [verified domain emails](https://github.blog/changelog/2020-05-19-api-support-for-viewing-organization-members-verified-email-addresses/)
- GitLab: [webhooks](https://docs.gitlab.com/user/project/integrations/webhooks/), [project webhooks API](https://docs.gitlab.com/api/project_webhooks/), [users API](https://docs.gitlab.com/api/users/)

Not checked against documentation, to confirm with the first adapter tests: OAuth scope coverage (`repo` including hooks), mention handling inside code spans, GitLab group hook tiers, `PATCH /app/hook/config`, GitLab member access levels, and GitHub's 25 MB payload limit.

## D. Results from implementation

### Confirmed in the provider documentation

- GitLab signing tokens are generally available from 19.1. The caller supplies `signing_token` as `whsec_` followed by a base64 key of 32 bytes. The signature is HMAC-SHA256 over `{id}.{timestamp}.{body}`, and the header can hold several `v1,…` values separated by spaces.
- GitLab disables a hook permanently after 40 consecutive failures. A successful test request (`POST …/hooks/:id/test/push_events`, 5 per minute) enables it again.
- GitLab group hooks need Premium or Ultimate. Without them Plane registers one hook per linked repository.
- GitHub `PATCH /app/hook/config` takes the App's JWT and `url`, `content_type`, `secret` and `insecure_ssl`.
- GitHub limits payloads to 25 MB, and the `repo` scope includes repository webhooks.

**Not confirmed**: how both providers treat mentions inside code spans, and the GitLab member access level 30 for Developer. The webhook payloads in the tests were written from the documentation, not recorded from a server.

### Decisions made while implementing

- The receiver also accepts `installation` events for suspended connections, since only such an event can end the suspension.
- Waiting for a rate limit does not count as a delivery attempt.
- The activity `source` also names the provider, so the text can say "by dana on GitLab".
- `IS_GIT_SYNC_ENABLED` is stored empty until an instance admin chooses a value. Empty means the default of the deployment, so instances that saved the earlier default also end up on (T155).

### Measured

Production builds behind the bundled proxy, 4 API processes, 8 worker processes, and a stand-in GitLab in a container on a private network:

| Check | Result | Target |
|---|---|---|
| 200 signed events in 58 s (the rate of 1,000 in 5 minutes) | acknowledged in 0.06 s median, 0.16 s at most; processed after 0.11 s median, 0.23 s p95 | 1 s; 5 s median, 30 s p95 |
| 1,000 signed events in 50 s (six times that rate) | all acknowledged, 0.36 s at most; processed after 20.5 s median, 26.9 s p95 (960 processed when measured; all later) | none |
| Signed event of 24 MB and of 26 MB | `202` and `413` | same |

In the same setup these parts of the quickstart scenarios were seen to work: 1; 2 for `http://127.0.0.1`; 4; 5 for *opened*; 6; 8 (same `401`); 12 except the second click; 13 up to sharing one repository; 18; and 19 (`404` for the API, `401` for events). A replay from the log was accepted. Planted tokens and secrets were found neither in a database dump nor in the API and worker logs. Everything else, including scenarios 3, 9 to 11 and 14 to 17, is covered by automated tests only.
