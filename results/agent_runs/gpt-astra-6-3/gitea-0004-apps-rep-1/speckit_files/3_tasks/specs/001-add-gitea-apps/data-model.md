# Gitea Apps data model

Use XORM integer IDs, UTC timestamps and explicit unique indexes. Keep app-owned relations in models/apps. Use existing user IDs for both personal and organization accounts. Every mutation below checks the feature flag and current authority inside its transaction.

| Record | Fields and invariants |
| --- | --- |
| App | ID, owner ID, unique normalized slug, display name, homepage, description, local logo key, public flag, unique bot and OAuth client IDs, hook ID, requested levels, event set, revision, site suspension and deletion times. Ordered registered callbacks belong to the client. Hook owns destination, enabled flag and protected secret. |
| AppKey | App ID, slot 1 or 2 unique per app, globally unique SHA-256 fingerprint of DER SubjectPublicKeyInfo, RSA public key, creation and last successful use times. Remove on deletion. |
| Installation | ID, app ID, account ID, installer ID, all or selected mode, account suspension time, created time. Unique app/account pair among live rows. Hard remove on uninstall and retain historical ID in audit and notices. Never reuse IDs. |
| SelectedRepository | Unique installation/repository pair, reverse index by repository. All mode has no rows. Selected with zero rows is empty. Require current ownership even for stored IDs. |
| BotGrant | Unique token digest, installation ID, issue and expiry times, revoked time, permission snapshot. GrantRepository stores unique grant/repository pairs indexed both ways. Remove affected pairs permanently on deselection or transfer. |
| Delegation | Existing OAuth grant links user and client. Bind app access and refresh digests to grant generation, expiry and revocation. Rotate refresh on use. Reconsent creates a fresh generation. |
| Preview and claim | Session, owner, canonical validated fields, staged logo, confirmed return URL and expiry. On confirmation replace preview with unique code digest, app/key IDs, encrypted credential bundle and ten-minute deadline. |
| Change | App ID, revision, actor, timestamp, old/new level or subscription per changed line, affected account IDs. Notification references revision and account. Keep removed lines visible. |
| Delivery | Unique source event ID plus installation ID for initial dispatch. Immutable lifecycle snapshot or ordinary event reference, account, repository, required level and hook ID. HookTask attempts retain parent, status, time and outcome. |
| Check run | Installation, app, repository, commit SHA, name, state, conclusion and timestamps. Bind updates to originating installation. Pending/in-progress maps to pending, completed success to success, other terminal results to failure. |
| Attribution | Object type and ID or repository and commit SHA, user ID, app ID and display name at action time. Preserve on deletion. |
| Audit and adoption | Existing audit event with actor, target, time, action and allowlisted changes. Issuance adds installation ID, repository count and levels. Admin baseline stores partner account, machine user ID, matched app ID, baseline date, installation and subsequent deactivation times. Count distinct baseline users once. |

## State and transaction boundaries

- Serialize owner quota and eligibility checks before inserting app, bot, client and hook atomically. Enforce slug and bot uniqueness in storage. Roll back conflicts. Serialize key operations and erase unclaimed bundles on key or app deletion. Keep a disabled bot and reserved historical identity after app deletion. Revoke grants and remove installations and active credentials.
- Effective installation requires enabled instance, live app and installation and neither suspension flag. Resume clears only its own flag. Existing unexpired grants resume subject to remaining coverage. Uninstall deletes grant membership and invalidates tokens permanently. Delegation alone carries no installation access.
- Serialize grant issuance with selection edits. Compute coverage from current account ownership and selection, intersect with requested names and store that snapshot. Reject unknown or excessive requests atomically. Recheck live state and membership on every use. Delegated rights intersect live app and user levels for each resource.
- Consume preview once under session and owner checks. Exchange uses a conditional delete or equivalent transactional claim with exactly one winner. Return material only after commit. Purge expired ciphertext and never log secrets, codes or credential-bearing URLs.
- Keep final lifecycle payload and protected signing reference through delivery policy retention even after uninstall. Ordinary attempts transition from queued to withheld, succeeded or failed. Retry and replay create linked attempts subject to fresh checks.
