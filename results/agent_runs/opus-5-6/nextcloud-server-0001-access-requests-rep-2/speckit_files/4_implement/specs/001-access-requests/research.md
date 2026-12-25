# Research: Access Requests for Files and Folders

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

All findings come from reading this checkout (36.0.0 dev). Nothing was executed; claims marked *verify* must be proven by a test during implementation.

## Findings that need attention outside this feature

### F1 – Federated shares cannot reach Kestrel's internal servers with the instance-wide switch off

The spec asked planning to verify this. **It does not work today.**

- `FederatedShareProvider::create()` → `Notifications::sendRemoteShare()` → `CloudFederationProviderManager` → `OCMDiscoveryService`. Each step uses `IClientService::newClient()` without `allow_local_address`.
- `Client::preventLocalAddress()` then rejects the host. `HostnameClassifier` treats `.internal` as local, and `IpAddressClassifier` rejects `10.40.0.0/16`.
- `davstorage_allow_local_address` only covers WebDAV file access, not discovery or share delivery.

**Consequence**: a request from `*.kestrel-site.internal` can be submitted and its name and picture looked up. Approving it fails, the request stays pending, and the decider sees the reason.

**Decision**: do not extend the lookup exemption to delivery. FR-043 limits it to lookups, and changing federation delivery is out of scope. Kestrel needs a separate, security-reviewed change to federation delivery, or the instance-wide switch, before it can use story 5. Other federated requesters are unaffected.

### F2 – The unified sharing sidebar does not list ordinary shares

With `sharing.unified_api_enable` on (off by default), the Sharing tab reads only the new backend (`lib/private/Sharing/SharingBackend.php`). This checkout has no bridge from `oc_share`, although a frontend comment mentions one.

**Decision**: build on `OCP\Share\IManager`. The Requests section and upgrade button render in both modes, but FR-028 (share visible in the Sharing tab) is met only in the default mode until a bridge exists.

### F3 – Fast automatic approval depends on the PHP setup

See R3. On PHP-FPM, SC-006 is met directly. On mod_php it needs a running `occ background-job:worker`; with five-minute cron it is missed.

### F4 – Telemetry collection lives in another repository

`survey_client` is not in this repository. We deliver the aggregates here (R14); sending them needs a follow-up there.

## Decisions

### R1 – Where the code lives

- **Decision**: extend `apps/files_sharing`. Make small changes in `apps/files` (not-found hook) and `core` (login link).
- **Rationale**: the spec says so, and the app already owns shares, notifier, activity providers, sidebar and public pages.
- **Alternatives**: a new app (excluded by the spec); `apps/sharing` (unified API, off by default).

### R2 – Submission never looks at the item

- **Decision**: a public submission validates syntax, inserts one row with stage `received`, creates a status token and answers. It never checks the item, existing requests, the decline cooldown or rules. Everything specific happens later in `RequestProcessor`.
- **Rationale**: FR-005 requires identical responses and timing for existing, missing, trashed and unsupported items. Identical work is stronger than padding slow paths.
- **Consequences**:
  - Requests for missing or unsupported items are stored as `undeliverable` and look pending until they expire.
  - Duplicates and cooldown hits become `suppressed` rows, which also look pending. A federated visitor therefore gets a working status link that cannot reveal or withdraw someone else's request.
  - Confirmation emails and remote lookups run for every external request, before the item is resolved, so neither reveals existence.
  - Only `open` rows are shown to deciders. A request for an ID that does not exist yet never surfaces when the ID is later assigned.
- **Alternatives**: random delay (statistically removable); fixed minimum time (fails when mail is slow).

### R3 – Processing after the response

- **Decision**: always enqueue `ProcessAccessRequestJob` (`QueuedJob`). When `fastcgi_finish_request` exists, a shutdown function also ends the response and processes the row at once. A conditional update on `processing_since` ensures one runner; the job does nothing if the row is done.
- **Rationale**: the server has no post-response facility. The job gives durability, the shutdown path gives speed.
- **Alternatives**: processing inside the request (leaks timing); job only (up to 5 minutes); flushing with `Content-Length` on mod_php (breaks silently with compression and would then leak timing); a second browser call (measurable by an attacker).

### R4 – Resolving a file ID without a user

- **Decision**: `ItemResolver` uses `IUserMountCache::getMountsForFileId()`, keeps the home mount whose internal path starts with `files/`, and loads the node from that owner's user folder. Anything else is unsupported.
- **Rationale**: this excludes trash and versions (other path prefixes), group folders and external storage (no home mount) in one rule. The owner's home root is also rejected, because it cannot be shared.
- **Alternatives**: raw `filecache` queries (skips the storage layer).

### R5 – Who is a decider

- **Decision**: `DeciderResolver`
  1. takes the owner plus users of shares on the item or its parents that carry the Share bit (`getSharesBy($owner, …, reshares: true)`), expanded through `IManager::getUsersForShare()`;
  2. for share types whose provider does not support that call (teams, Talk, Deck), uses `getAccessList()` as the candidate set;
  3. confirms each candidate live: account enabled, sharing not disabled for them, Share bit in the merged permissions of `getUserFolder($uid)->getById($id)`, and not the requester.
- **Rationale**: step 3 is authoritative and matches how `ShareAPIController` and `RestrictInteractionListener` merge permissions. Steps 1–2 only avoid setting up the filesystem for everyone with access.
- **Note**: when `shareapi_allow_resharing` is off, `SharedStorage` drops the Share bit, so only the owner remains.
- **Alternatives**: `ShareAPIController::hasResharingRights()` (private and tied to the session user).

### R6 – Limiting what a decider can grant

- **Decision**: `GrantCalculator` returns the highest level whose permissions are within both the requested level and the decider's merged permissions. When the decision is applied, a `RestrictInteractionEvent` is also evaluated for the **decider**.
- **Rationale**: the share is created with `sharedBy = owner` (D6, FR-028). `Manager::generalChecks()` then checks only the owner, so without our own check a decider with View + Share could grant Edit.
- **Details**:
  - Files: View = 1, Edit = 3, plus 16 for Share. Folders: View = 1, Edit = 15, plus 16.
  - Email share on a folder: Edit needs `shareApiLinkAllowPublicUpload()`, otherwise only View can be granted.
  - The event writes an audit entry on every call. Use it only when a decision is applied, not when listing or previewing.

### R7 – Carrying a download ban to the new share

- **Decision**: move `ShareAPIController::checkInheritedAttributes()` into a service that takes a user ID. Call it for the decider; the controller calls it for the session user as before.
- **Rationale**: run with the owner it would always allow downloads and lose the ban (FR-020).
- **Federated shares**: `FederatedShareProvider::addShareToDB()` has no attributes column, so a ban is silently lost. A decider with a download ban therefore cannot approve a federated request and is told why.

### R8 – Creating or raising the share

- **Decision**: `ShareGrantService` looks for the requester's own share first and never relies on `createShare()` to detect it.
  - User share exists: raise to `existing | requested`, set `sharedBy` to the owner, keep expiry and attributes, call `updateShare()`.
  - Email or federated share exists: raise it the same way; for email, send the link again.
  - None: `createShare()` with `sharedBy = owner`, then check that the returned share has the expected type, recipient and permissions.
- **Rationale**:
  - For user shares, `createShare()` swallows `AlreadySharedException` and returns the *old* share with its old permissions. It can even return a group share.
  - The email and federated providers throw a generic exception instead.
  - Keeping a weaker resharer as `sharedBy` makes `updateShare()` fail its permission check.
- **Passwords**: `verifyPassword(null)` throws when passwords are enforced. The service generates one with `GenerateSecurePasswordEvent` whenever `shareApiLinkEnforcePassword(checkGroupMembership: false)` is true, because group exemptions are evaluated for the session user only.
- **Mail**: if `sharing.enable_share_mail` is off, email shares never reach the recipient, so requests by email are unavailable.
- **Acceptance**: the instance's share acceptance setting is respected. If acceptance is needed, the requester gets the usual accept notification.

### R9 – Exactly one outcome

- **Decision**: claim, act, finalise.
  1. `UPDATE … SET state = deciding WHERE id = ? AND state = pending`; proceed only if one row changed.
  2. Create the share outside any transaction (it may send mail or call a remote server).
  3. Set `approved`, or return to `pending` with the reason if it failed.
- Withdraw, expire and replace use the same conditional update from `pending`. `deciding` is shown as pending.
- A job repairs claims older than 10 minutes: approved if a matching share exists, otherwise pending.
- One pending request per person and item is enforced by a unique nullable `active_key`, cleared on closing.
- **Alternatives**: a transaction across mail and HTTP calls (long locks, cannot undo a sent email); `ILockingProvider` (may be disabled).

### R10 – Secrets

- **Decision**: a token table with random 48-character tokens from `ISecureRandom`. Only the SHA-256 hash is stored, with `kind` (`status` or `decision`) and, for decisions, the decider's user ID. Every lookup includes `kind`. Resending a confirmation adds a new token.
- **Rationale**: meets FR-022 to FR-024. A plain hash is enough for high-entropy tokens, and a database leak yields no usable links.
- **Alternatives**: one shared token (rejected by D2); signed links with parameters (not revocable individually).

### R11 – Keeping tokens out of the logs

- **Finding**: `LogDetails` writes the request URL into every log entry, **including audit entries**. A token in the URL of a request that logs anything would break FR-051.
- **Decision**: `GET` pages are static shells: they do not look up the token, touch files or emit events. JavaScript sends the token in the body of a `POST`, and all work happens there. Avatars are returned inside that JSON, not by a URL with a token.
- **Also gives**: mail scanners change nothing (FR-021, SC-010). Pages send `Referrer-Policy: no-referrer` and `Cache-Control: no-store`.
- **Residual**: web server access logs still contain the `GET` URL, as they do for public share links. Documented for administrators.
- **Alternatives**: token in the URL fragment (some mail link rewriters drop it).

### R12 – Remote name and picture

- **Name**: there is no public API; `GET /profile/{user}` needs a login. Read `displayname` from the initial state in the public profile page `/index.php/u/{user}`. If it is missing or private, use the name from the form.
- **Picture**: `/index.php/avatar/{user}/128`, used only when the header `X-NC-IsCustomAvatar: 1` is present. Accept PNG, JPEG or WebP; check dimensions before decoding; re-encode to PNG at 128 px; store in app data. SVG is refused.
- **Limits**: 5 s per request, 10 s in total, 1 MiB per response, 3 redirects.
- **Alternatives**: the global lookup server (tells a third party who is asking).

### R13 – Protecting the lookup against internal addresses

- **Decision**: `RemoteProfileClient` follows redirects itself. For each hop it
  1. accepts `https` only, or `http` for listed hosts;
  2. checks the name with `IRemoteHostValidator` unless the name is listed;
  3. resolves all A and AAAA records and checks each address;
  4. connects only to a checked address using `CURLOPT_CONNECT_TO`, with `allow_local_address` set for this request and automatic redirects off.
- **Address rule**: allowed if public, inside a listed range, or if the *name* is listed. Loopback and link-local addresses are always refused unless a listed range contains them.
- **Rationale**: `allow_local_address` turns off name checks, redirect checks *and* DNS pinning together. Setting it for listed hosts without our own checks would allow rebinding and redirects into the internal network.
- **List syntax**: exact name, `.suffix` for subdomains, or a CIDR range parsed by `OCP\Security\Ip\IFactory`.
- **Verified** (24 December 2026, curl 8.14.1, `proxy` set to a logging HTTP proxy): the proxy received only `CONNECT 127.0.0.1:8483`, the checked address, never the host name. TLS was still verified against the name.
- **Alternatives**: changing `DnsPinMiddleware` for everyone (wider risk).

### R14 – Metrics

- **Decision**: a small daily counter table and an OpenMetrics exporter next to `SharesCountMetric`. Internal link opens are counted from a typed event sent by `apps/files`, only while telemetry is on (`survey_client` enabled, or the new exporter not skipped and used).
- **Rationale**: no per-user data and no writes on link opens for instances that have not opted in.

### R15 – Files app: replacing "not found"

- **Decision**: `files_sharing` registers a hidden Files view `access-request` with a custom `emptyView`. When `FilesList.vue` cannot find the requested file and that view exists, it navigates there instead of showing the toast.
- **Rationale**: hidden views and `emptyView` are existing extension points (the search view is hidden). It covers both `/f/{id}` and `/apps/files/files/{id}`. With the feature off the view is not registered, so behaviour is unchanged. Trash handling runs earlier on the server.
- **Reference widget**: its "File cannot be accessed" state gets a link to `/f/{id}`. In public contexts it stays as it is.
- **Alternatives**: a server redirect in `ViewController` (misses the second URL).

### R16 – Login page link

- **Decision**: `files_sharing` listens to `BeforeLoginTemplateRenderedEvent`, parses `redirect_url`, and provides the request URL as initial state. `Login.vue` shows the link when it is present.
- **Rationale**: core needs no knowledge of the feature's rules. The URL is generated from the numeric ID only, never copied from the parameter.
- **Alternatives**: `IAlternativeLoginProvider` (would appear as a login method).

### R17 – Rate limits

- `#[AnonRateLimit(20, 3600)]` and `#[UserRateLimit(20, 3600)]` on submission; `#[BruteForceProtection]` with `throttle()` on malformed submissions and unknown tokens.
- Valid submissions are not throttled: the throttler blocks after 10 attempts in 30 minutes, which would undercut the 20 per hour an office behind one address may need.
- Confirmation emails: the row is marked first, then marks for that address in the last 24 hours are counted. `ILimiter` is unsuitable because it also keys by IP address.

### R18 – Hostile text

- Control and bidirectional characters are removed and names reduced to one line on input. Vue text interpolation, `IEMailTemplate` escaping and rich-object `highlight` parameters are used for output.
- Mail clients turn `evil.com` into a link by themselves, so a helper breaks up URL-like text in emails with invisible characters.

### R19 – Smaller choices

| Topic | Decision |
|---|---|
| Email buttons | `IEMailTemplate::addBodyButtons()` (new in 36); avatar with `IMessage::attachInline()` |
| Audit | `CriticalActionPerformedEvent` with a stable operation name; no change to `admin_audit` |
| Out of office | `IAvailabilityCoordinator`; only the fact is shown, not the absence message |
| Cloud ID of this instance | Refused with "log in instead" for any user name, so accounts cannot be probed |
| Email comparison | Lower-cased address; domains compared in ASCII (punycode) form |
| Support reference | 8 characters without look-alikes, found with an `occ` command |
| Admin settings | Own form in the existing Sharing section, because the server list needs validation |
| New dependencies | None |
