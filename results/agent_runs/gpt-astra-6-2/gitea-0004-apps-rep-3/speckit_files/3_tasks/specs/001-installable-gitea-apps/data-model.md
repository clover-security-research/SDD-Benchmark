# Data model for Gitea Apps

Names below describe proposed logical records. Use XORM models registered with `models/db` and a forward schema migration. Existing rows use absent app references for ordinary Gitea activity.

## Registration and ownership

| Record | Fields and relationships | Invariants |
| --- | --- | --- |
| App | ID, owning user or organization ID, display name, normalized unique slug, description, homepage, local avatar key, visibility, unique bot ID, unique OAuth2 application ID, app webhook ID, requested permission map, requested events, settings revision, site suspension state | One registration per slug across the instance. Validate permission and event names against the server catalog. Public directory entries expose public profile fields only. |
| Bot | Persisted `models/user.User` with positive ID, `UserTypeBot`, unique lower name derived from the slug | Dedicated to one app, excluded from seats and interactive sign-in. Reserve the name under the same uniqueness rule as human accounts. Retain a historical author identity after deletion without granting authority. |
| Signing key | App ID, SHA-256 fingerprint, public RSA key, created time | Unique fingerprint, at most two active keys per app. Delete the key from the active lookup immediately. Return PEM private material only during the one-time handoff. |
| OAuth client and webhook | Linked OAuth2 application holds client ID, hashed secret and exact registered callback list. One app webhook owns destination, signing secret and active flag across installations. | Only the owning account manages these. Keep signing credentials out of ordinary DTOs, history, audit diffs and logs. The webhook secret must be recoverable by the sender. |
| Manifest preview and conversion | Preview bound to session, owner, submitted fields, validated return URL and staged local avatar. Conversion stores code digest, app ID, expiry and sealed handoff bundle containing credentials and first key. | Preview has no registered identity. Confirmation revalidates ownership, fields and quota and atomically creates registration and conversion. Consume the code once in a conditional transaction, erase the bundle on success or expiry, and garbage collect expired previews and unused avatars. |

Serialize registration against its owner and key creation against its app, using the same transaction in every creation path. Roll back the entire registration on quota, bot, client or slug conflicts. Ordinary key generation discards private material after the response. The encrypted manifest bundle exists only until redemption or ten minutes after issue.

## Installation, review and credentials

| Record | Fields and relationships | Invariants |
| --- | --- | --- |
| Installation | ID, app ID, target account ID, selection mode, approved permissions and events, reviewed revision, state, credential generation, created/updated times | At most one current installation per app/account. Private apps require owner = target at installation time. Changes to visibility preserve existing installations. A removed installation ID never identifies a future installation. |
| Selected repository | Installation ID and repository ID, unique together, index by repository | Accept repository IDs owned by the target only. In all mode derive coverage from current ownership. In selected mode also require a selection row. Remove selections on transfer out or deletion. |
| Installation request | App, target account, requesting repository and user, pending/resolved status | A repository admin can request installation. An account owner decides after review. Deduplicate a pending request for the same app and repository. |
| Installation credential | Unique token selector and secret digest, installation ID and generation, issued/expiry times, effective permission snapshot, revoked state, snapshot repository IDs in indexed child rows | Bind to exactly one installation. Refuse the entire request if any requested ID or permission exceeds the grant. Expiry is bounded by instance configuration and one hour. Snapshot enumerated IDs even for an all-mode credential. |
| User authorization | Existing OAuth2 application, authorization code and user grant. Link the client to the app and carry the grant identity through access and refresh tokens. | Consent denied creates no grant. Revocation blocks both access and refresh for the grant. App-client defaults are eight hours for access and 30 days for refresh. Every delegated resource action resolves the applicable installation and checks current user authority. |

The permission map covers contents, issues, pull requests, commit statuses/checks, releases and packages, each ordered none < read < write. Metadata is read-only inside coverage. Organization membership is read-only and scoped to the installed organization. Use an explicit operation-to-permission mapping, since existing repository units alone do not express every permission.

On app edits, intersect reviewed and requested grants for new tokens and ordinary events. Remove obsolete approvals when reducing a grant so later re-expansion requires fresh consent. A pending review references the requested revision and a before/after diff. Notify installation owners in-app and by email; approval compares revisions and stores only the reviewed changes. A token already issued retains its permission ceiling until expiry, subject to immediate containment. Delegated requests re-evaluate current grants.

Active installations can become suspended, restored or removed. Suspension invalidates outstanding credentials by advancing the installation generation in the same transaction. Site suspension invalidates credentials across the app; restoration allows fresh credentials. Uninstall removes all live authority and preserves minimal lifecycle delivery and audit identifiers. At every request intersect the credential's repository snapshot with current ownership and selection. Prune affected token membership on explicit removal or transfer so adding the repository back does not revive its old membership. No expansion adds repositories to existing tokens. Evaluate the instance enable switch at each authentication and dispatch boundary.

## Activity, attribution and reporting

| Record | Fields and relationships | Invariants |
| --- | --- | --- |
| Delegated attribution | App ID, display-name snapshot, author user ID, object kind and stable object key. For API commits use repository ID and Git object ID. For issue, comment, release and review use object ID. | Keep native author fields. Record attribution with object creation and render it on subsequent reads even when the app has been deleted. Associate Git metadata only with commits actually created by the API operation. |
| Check run | ID, app ID, installation ID, repository ID, head SHA, check name, status, conclusion and timestamps | Only the originating app in a covering installation can update its run. Queued/in-progress runs lack a conclusion; completed runs have one. Match required checks by head SHA, check name and originating app; preserve existing status-context branch rules. |
| Delivery | Existing webhook task, app ID, installation ID, account ID, repository ID when applicable, event kind, lifecycle flag, delivery UUID, attempt/result and timestamps | Enqueue lifecycle records with the grant mutation. Retain minimal account/installation identifiers for uninstall. Recheck ordinary event subscription, permission and coverage before initial dispatch, retry and replay. Record suppressed attempts without transmitting their payload. |
| Audit event | Existing audit action, actor, app, installation, target and time; whitelisted changed fields, issuance repository count and granted permission levels | Persist applicable state changes and issuance alongside audit records. Exclude assertions, token values, signing material and secrets. |
| Adoption mapping | Partner baseline account and capture date, baseline machine user ID, matching replacement installation ID and verified deactivation time | Count distinct baseline users that were deactivated after a matching installation. Keep baseline users without a match in the denominator. |

Registration and installation totals derive from current rows. Count issuance by hour from durable issuance events, including subsequently revoked tokens. Derive delivery success rate from recorded attempted deliveries, excluding suppressed events. Keep partner baseline mappings explicit so report results can be traced back to the measured cohort.
