# Phase 1 data model

Use XORM IDs and repository timestamp conventions. Register new tables for fresh installs and upgrades. Use composite unique indexes for the pairs below. Avoid database-specific partial indexes.

| Record | Fields and invariants |
|---|---|
| App | ID, owner user/org ID, unique normalized slug, name, description, homepage, local logo key, visibility, unique bot ID and client ID, callbacks, webhook URL, encrypted secret, active flag, permission map, events, revision, global suspension actor/time. Client secret verified by digest. |
| AppKey | App ID, slot 1 or 2 unique per app, unique SHA-256 fingerprint of public DER, RSA public key, created and last successful proof times. Delete to free slot. |
| Installation | ID, app/account unique pair, installer, all/selected mode, local suspension actor/time, created time, reviewed revision. Remove live row on uninstall. Never reuse its ID. |
| Selection | Unique installation/repository ID pair for selected mode. Require current account ownership. All mode resolves current account repositories dynamically. |
| InstallationToken | Unique digest, installation ID, issued/expiry/revocation times, permission snapshot. TokenRepository uniquely pairs token and repository ID. Index repository first for invalidation. |
| Consent | Unique user/app pair, linked OAuth grant, consent generation and revocation time. Bind access and rotating refresh digests to generation and expiry. Revocation invalidates both even after reconsent. |
| Attribution | Unique object kind and ID (repository plus SHA for commits), app ID, display name and acting user. Persist with successful creation and preserve after deletion. |
| Manifest | Submitter, owner, validated fields, reviewed return URL, staged image, expiry and confirmation state. Conversion stores unique code digest, app ID, encrypted handoff and expiry. |
| Change | App revision, previous/new permissions and events for review and notification. Retain updated indicators until that installation acknowledges the revision. |
| Delivery | HookTask extension with installation/account, event ID, repository if applicable, lifecycle flag, payload, destination reference, attempt time, outcome and replay parent. Unique original per event and installation. Retain encrypted terminal signing material until retries finish. |
| CheckRun | ID, app, repo, SHA, name, status, conclusion and timestamps. Index repo/SHA/app/name. Only newest run updates its required context. |
| Audit and adoption | Audit action, actor, timestamp, target IDs, changed field names and issuance summary. Partner baseline uniquely identifies account and machine user, mapped app, installation date and deactivation date. |

## Transitions and consistency

- Serialize quota checks on owner, enforce unique slug and bot name in the creation transaction. Disable password and interactive login. Exclude bots from seat queries. Delete registration access, linked client and keys together, retaining inert bot attribution.
- Local and global suspension are independent flags. Effective active requires instance enabled, live app and installation, neither flag set. Resume preserves unexpired tokens. Uninstall cascades through token scopes. App deletion applies uninstall to every account.
- Issue from a consistent current selection. Intersect frozen repository IDs with live coverage. On removal, transfer out or mode narrowing delete affected token pairs in the same transaction so re-addition cannot restore old scope. Rename preserves IDs. Linearize issuance and removal against repository ownership changes.
- Confirm preview once with owner and quota revalidation. Generate credentials and first key in that transaction. Atomically claim unexpired conversion and clear ciphertext before returning secrets. Purge abandoned handoffs and staged images on expiry.
- Queue ordinary events only after commit. Recheck current subscription, active destination, grant and resource on dispatch and replay. Drop ineligible tasks. Preserve removal notices independently of live rows.
- Count live registrations and effectively active installations, issuance over the trailing hour and successful completed attempts divided by completed attempts over that hour. Show no data for zero attempts. Count distinct baseline users deactivated after matched installation, divided by confirmed baseline size.
