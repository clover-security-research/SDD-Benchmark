# Phase 0 Research: Access Requests

All unknowns were resolved from the repository; no NEEDS CLARIFICATION remain. Decisions taken without a human to ask are marked **(auto-decided)**.

## 1. Where the feature lives
- **Decision**: `apps/files_sharing`, namespace `OCA\Files_Sharing\AccessRequests`, plus small hooks in `apps/files` (`ViewController::showFile`) and `core` (login).
- **Rationale**: Spec assumption "no new app"; the app already registers share notifier, activity providers, OpenMetrics and migrations (`Version36000…`). Info.xml targets NC 36.
- **Alternatives**: New app (rejected by spec); put it in `lib/` core (bloats core, no isolation).

## 2. Handling `/f/{fileid}`
- **Decision**: `ViewController::showFile` currently catches `NotFoundException` and redirects to `files.view.indexViewFileid`. Keep that for existing behaviour; before redirecting, ask `AccessRequestService::cardFor($fileid)`. If an item exists but is inaccessible and the feature is enabled, render the request-card page (Vue entry in files_sharing) instead. If the id does not exist (or is trashed) render "This item no longer exists". Master switch off ⇒ original code path.
- **Rationale**: Existing links keep working (FR-001, FR-038); the id lookup uses the root-folder/filecache by id as admin (no mount of the requester), so existence is decidable without leaking beyond the card fields.
- **Alternatives**: Handle in the Files frontend "file not found" toast (needs data the user cannot fetch via DAV); new URL (breaks links).

## 3. Enumeration resistance (FR-007)
- **Decision**: Card and preview endpoints use `#[UserRateLimit]` / `#[AnonRateLimit]` (window ~ 1 h) and a stricter bucket for ids that miss or are rejected (group folder/external storage count as "inaccessible"). Anonymous thumbnail only when admin setting is on (FR-005). Responses for non-existing and trashed use identical payload.
- **Rationale**: Attribute-based rate limiting is the existing mechanism (`lib/public/AppFramework/Http/Attribute`); `IThrottler` is for auth brute force. 
- **Alternatives**: Signed card links (breaks "existing links work unchanged").

## 4. Secrets and tokens (FR-021, FR-022, FR-030)
- **Decision**: Requester status token and each decider secret are 32-char `ISecureRandom` values, stored hashed (SHA-256 of a high-entropy token is sufficient; compare with `hash_equals`). The decider secret row stores request id, decider uid, hash. Email link → `GET` landing page (no state change, shows request + buttons) → `POST` with CSRF-safe one-time confirm. The decider shown in activity comes from the secret row. Decision always re-resolves the decider's current Share permission.
- **Rationale**: Defeats self-approval via status link, spoofed `by`, and scanner prefetch.
- **Alternatives**: Single shared token (spec rejects); signed JWT-like links (revocation harder).

## 5. First decision wins (FR-018)
- **Decision**: Conditional `UPDATE … SET status=… WHERE id=? AND status='pending'`; the caller that gets one affected row proceeds to create the share, others read the final state. Share creation errors roll the status back to pending inside a DB transaction.
- **Alternatives**: Row locks (not portable on sqlite); application-level mutex (not cluster safe).

## 6. Deciders (FR-014/15/17)
- **Decision**: `DeciderResolver` takes the owner plus users with Share permission found via `IShareManager::getAccessList($node, true, true)` filtered to those with the SHARE bit (groups/teams expanded there), recomputed at decision time. Out-of-office via `OCP\User\IAvailabilityCoordinator`/`IOutOfOfficeData`; last modifier from the file's `getOwner`/versions author (`OCP\Files\FileInfo::getLastModifiedBy` equivalent via activity/lock metadata, fallback to owner). Cap: decided level ≤ decider's `Node::getPermissions()` for that decider (via their user folder).
- **auto-decided**: If the last modifier cannot be determined, notify only the owner.

## 7. Share creation (FR-019)
- **Decision**: Use `IManager::newShare()` with `setSharedBy(owner)`, `setShareOwner(owner)`, type `TYPE_USER` / `TYPE_EMAIL` / `TYPE_REMOTE`, then `IManager::createShare()`, which enforces expiry, password policy, group restrictions. Failures surface as `GenericShareException` message and leave request pending. Upgrades call `IManager::updateShare()` on the existing share. Level mapping: View=READ, Edit=READ|UPDATE|CREATE|DELETE (single file: READ|UPDATE), Edit&share adds SHARE.
- **Alternatives**: Direct DB inserts (bypass policies).

## 8. Email requesters and domain rules (FR-026)
- **Decision**: Requester must confirm the mailbox: the confirmation mail contains a verify link; until verified the request is processed normally by deciders. Domain rule auto-approval runs when verification succeeds. The share link is only emailed, never returned in the HTTP response. Group rules apply only to logged-in local users.
- **Rationale**: Anyone can type an address at a trusted domain.
- **Existing local account with same email**: submit is refused with a "log in" hint (rate-limit shared, no account existence oracle beyond what login offers; response is the same generic text for all emails with an additional redirect only when the address matches — **auto-decided** acceptable because spec mandates redirect).

## 9. Federated lookup (FR-031/32)
- **Decision**: `RemoteProfileFetcher` uses `IClientService` with `nextcloud_internal`-style safeguards: timeouts 3 s connect / 5 s total, response size limit 1 MiB for profile and 512 KiB for avatar, max 3 redirects. Each hop's host is checked with `IRemoteHostValidator` for public hosts; hosts on the admin allowlist (`access_requests_allowed_hosts`, hostnames or CIDR) skip the private-range block only for this fetcher. Avatars are validated with `getimagesizefromstring`/`OCP\IImage` and re-encoded to PNG before storage. Failure ⇒ proceed with given name, no avatar.
- **Rationale**: Instance-wide `allow_local_remote_servers` stays off; redirect targets re-validated to stop redirect-to-internal.
- **Alternatives**: Client `allow_local_address` option globally (SSRF); no lookup (misses spec).

## 10. Rate limiting public submit (FR-033)
- **Decision**: `#[AnonRateLimit(limit: 20, period: 3600)]` on the submit endpoint, plus `ILimiter` buckets keyed by item id and by requester email hash (e.g. 5 per item per hour, 3 per email per hour). **auto-decided** numbers beyond the spec's 20/h/IP.

## 11. Notifications, mail, activity, audit, telemetry
- **Decision**: Notifications through `INotifier` with three actions (approve, approve view-only, decline) as API links for logged-in deciders; mail via `IEMailTemplate` with buttons to the landing page; Activity provider in `Activity/` with stream settings for owner/decider; audit via `OCP\EventDispatcher` custom events consumed by a new `admin_audit` listener; telemetry via an `OpenMetrics` metric collection exposing aggregate counts (opt-in through existing OpenMetrics/serverinfo gating). "Not found rate" counted in `showFile`.
- **auto-decided**: Telemetry exported as OpenMetrics counters/gauges only; median time computed from stored timestamps at scrape.

## 12. Admin settings (FR-034)
- **Decision**: Keys defined in the app's `ConfigLexicon` (`access_requests_enabled`, `…_email_enabled` default from `shareapi_allow_links` email share, `…_federated_enabled` default from outgoing federation, `…_rules_enabled`, `…_expiry_days` 1–90, `…_allowed_hosts`, `…_public_thumbnails`). Section rendered in the existing Sharing admin settings (`apps/settings/lib/Settings/Admin/Sharing.php`) as a sub-block.

## 13. Expiry (FR-010)
- **Decision**: `ExpireRequestsJob` (`TimedJob`, hourly) marks pending requests older than the configured period expired, dismisses notifications and notifies requesters.

## 14. Frontend
- **Decision**: New Vue entry points for card/public/status/decision pages, a sidebar "Requests" section registered with the existing sharing sidebar tab (and `RequestEditAccessButton` in `SharingEntry*`), and a link under the login form driven by initial state. Text rendered via Vue interpolation only (no `v-html`) to meet the plain-text rule.
