# Phase 1 data model

Use generated IDs, existing account and repository IDs, UTC timestamps and XORM transactions. Register new tables for fresh installs and upgrade through modelmigration/v29. Index both installation lookup directions and cleanup deadlines.

## Registration

- **App** — owner ID, unique normalized slug, name, homepage, description, logo object key, public flag, ordered callbacks, unique bot and OAuth client IDs, hook ID, permission map, event set, revision, global suspension time and credential generation. Keep a previous configuration diff for Updated labels. Require valid HTTP(S) destinations and exact callback matching. Keep slug stable to preserve bot identity. Enforce uniqueness against user names and check owner capacity inside the creation transaction.
- **Bot** — UserTypeBot named slug plus [bot]. Retain inert author records on deletion. Never reuse historical identities. Hash client secrets and protect the recoverable hook secret with instance encryption.
- **Key** — app ID, public RSA key, unique SHA-256 fingerprint of DER SubjectPublicKeyInfo, creation time. Lock the parent for the two-key limit. Delete to invalidate immediately. Return private PEM once.
- **Preview** — short-lived session-bound nonce, owner, validated manifest including return URL, staged logo and expiry. Cancel or confirm once. **Conversion** stores unique code digest, app ID, encrypted credential bundle and ten-minute deadline. Atomically claim and clear on redemption. Reject expired codes even before cleanup. Delete pending bundles with the app.

## Access

- **Request** — requester, repository, app, account and pending/resolved state. Notify account owners. Never include requests in authorization queries.
- **Installation** — unique (app, account), installer, all or selected mode, local suspension time, generation and creation time. **Selection** has unique (installation, repository). Empty selected means none. Require current ownership. Transfer or deletion removes old selections and token coverage permanently. All mode follows new repositories on next issue.
- **Installation token** — unique digest, installation, app and installation generations, permission snapshot, expiry and revocation time. **Token repository** has unique (token, repository). Resolve names against the target at issuance, validate the entire subset and insert in one transaction. Omitted dimensions inherit current scope. Explicit permission maps default missing optional units to none. Metadata is always read. Contents, issues, pull requests, statuses/checks, releases and packages allow none/read/write. Members stops at read.
- **Live decision** — require enabled Apps, valid credential, matching generations, active app and installation, current coverage and token repository membership. Use snapshot permissions even after configuration edits. Remove snapshot links on deselection, including transitions from all. Serialize issuance with control changes or check revisions before commit.
- **Suspension** increments the corresponding generation. Restore clears only that suspension flag. Uninstall deletes selection and tokens and retires the ID. Reinstall creates a new ID. App deletion cascades through keys, client, grants and installations after capturing lifecycle notices. Preserve historical audit and authorship.
- **Delegation** — linked OAuth grant, user, access expiry, rotating refresh digest and 30-day expiry. Revocation invalidates both immediately. Evaluate live installation scope and user rights together on every use. Suspension pauses delegation. **Attribution** stores actor, app ID and display name by publication type and object ID (repository and SHA for commits), independent of grant lifetime.

## Delivery and reporting

- **Hook and task** — one destination, secret, enabled flag and event set per app. Uniquely pair source event ID and installation for initial fan-out. Store installation/account snapshot, repository ID, lifecycle flag, payload, attempt number, next attempt, outcome and replay parent. Retain protected signing and destination data for pending deletion notices only until terminal delivery.
- **Check run** — app, repository, head SHA, name, state, conclusion and timestamps. Queued → in progress → completed, allowing immediate completion. Only the originating app updates it. Latest run per app/name/head determines the reserved context. Only success satisfies a required check.
- **Audit** — actor identity and kind, timestamp, action, target, installation, sanitized changed fields, issuance repository count and permissions. Append with each registration, key, installation, selection, suspension, restoration, deletion and issuance mutation. Record no credential values or request bodies.
- **Metrics** — count live registrations, effectively active installations and issuance rows in the trailing hour. Divide successful attempts by completed attempts, excluding skips. For partner baselines record machine user, target account and matching app IDs and compare deactivation time with installation history. Count each matching deactivation once. Keep names and IDs out of metric labels.
