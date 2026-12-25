# Gitea Apps data model

The proposed records use Gitea integer IDs, XORM models and versioned changes under `modelmigration/`. Register new models with `models/db`. Use additive tables and optional associations so existing OAuth clients, webhook tasks, branch rules and historical content retain their existing behavior.

## Registration and ownership

| Record | Fields and relationships | Invariants |
| --- | --- | --- |
| App | ID, owner user/organization ID, unique normalized slug, display name, homepage, description, visibility, avatar key, bot user ID, OAuth client ID, destination hook ID, permission and event sets, configuration revision, suspension/deletion times, access generation | Each bot, confidential client and destination belongs to one app. Authorize maintenance against current account ownership. Retain identity and display information after deletion. |
| Bot | Existing user row with `UserTypeBot`, unique canonical username and normalized name, linked by app ID | Reserve the generated `<slug>[bot]` through internal registration. Exclude from seat counts and interactive login. Its identity may author objects across accounts, while access always comes from one installation. |
| Client and destination | `OAuth2Application` with exact registered callbacks and client secret verifier, app-scoped webhook with URL, active flag and signing secret | Require user consent. Route management through app ownership checks, including legacy settings paths. Protect the recoverable webhook secret using instance secret storage. |
| Signing key | ID, app ID, slot (1 or 2), SHA-256 fingerprint, RSA public key, creation time | Unique (app, slot) and (app, fingerprint). Show private PEM once. Delete key row to disable verification immediately. |
| Manifest preview | Short-lived state bound to the signed-in registrant, proposed owner, validated manifest, approved redirect, temporary local logo | Recheck ownership, capacity and collisions on confirmation. Expire unused previews and temporary images. |
| Manifest conversion | Unique random code digest, app ID, expiration, encrypted one-time response | Use the random code as input to a standard key derivation function for the response encryption key. Store only the digest and authenticated ciphertext. Atomically consume and erase the ciphertext before returning credentials. Purge expired handoffs. |

Serialize registrations for the same owner before counting live apps against its limit. Use one transaction for app, reserved bot name, OAuth client, hook, and initial key/handoff when required. A collision or limit failure rolls the entire registration back. The manual key flow persists only the public key. The manifest flow holds encrypted private material for at most ten minutes, then retains only the public key.

## Installation and delegated access

| Record | Fields and relationships | Validation and lifetime |
| --- | --- | --- |
| Installation | ID, app ID, installing account ID, all/selected mode, approved permissions/events, reviewed revision, suspended/deleted state, access generation | One live installation per app/account. A reinstall obtains a fresh ID. Keep deleted identity available to lifecycle delivery and audit, omit it from live management. |
| Selected repository | Installation ID, repository ID, unique pair | Check current repository owner on selection, access and delivery. Remove selection and affected token membership on transfer/removal. In all mode discover eligible repositories by current owner. |
| Permission review | Installation ID, requested revision, changed lines with previous/new values, acknowledgment timestamp | For each change, compute a diff and queue owner notifications. An increase stays pending until the owner accepts that revision. Trim approvals on reduction so a later increase cannot silently restore removed access. |
| Installation request | App ID, repository ID, account ID, requesting admin ID, state and time | Notify current account owners. Only a separate confirmed installation grants access. |
| Installation token | ID, secret verifier and lookup index, installation ID, creation/expiry/revocation time, issue-time app and installation generations, granted permission vector | Check expiry (maximum one hour), revocation, installation and app status/generations and global enablement on each protected operation. Self-revocation affects this token only. |
| Token repository | Token ID and repository ID, unique pair; index by repository | Materialize issue-time selection even for all mode. A new repository requires fresh issuance. Removing coverage deletes affected memberships so re-adding a repository cannot restore an old token. |
| User consent | Existing `OAuth2Grant` unique to user and client, authorization code, refresh lineage and expiration | App access defaults to eight hours and refresh to 30 days. Validate the live grant on access and refresh. Resolve the active installation for each target; intersect current user rights with approved and requested app permissions. |

Metadata has a fixed read grant. Contents, issues, pull requests, commit statuses and checks, releases, and packages have ordered none/read/write levels. Organization members has none/read and requires an organization target. Compute the issue-time ceiling as the lesser of requested and approved permissions in each category. Omitted optional permissions in the registration default to none. An omitted narrowing filter inherits its ceiling, an explicitly empty repository list grants zero repositories, and an out-of-range input rejects the entire issuance. Serialize conflicting issuance, lifecycle and selection writes against the same installation state.

Suspension increments the installation or site-wide app generation. Resume changes status while retaining the increment, which forces fresh issuance. Site suspension dominates local resume. Uninstall removes live coverage and invalidates credentials; app deletion does the same across installations. Keep app permission edits independent of these generations so ordinary reductions take effect at the next installation-token issue and previous snapshots age out as specified.

## Authorship, branches and checks

Store the acting user in existing author fields. Add an optional app association on issues, comments, reviews and releases. For API-created commits, persist a (repository ID, full commit object ID) provenance row with app and actor IDs once the Git object exists. Populate the association from authenticated request context and keep it after consent revocation or app deletion. Render historical delegated objects with their user and app, and autonomous objects with the bot user.

Extend status provenance with the publishing app ID. A check run records ID, repo ID, commit object ID, app ID, installation ID, check name, status, conclusion and timestamps. An in-progress run can complete with a conclusion. Bind updates to the publishing installation. A required check on a protected branch binds the app ID and check name/context to the branch rule and evaluates the current head commit. A matching name from another publisher cannot satisfy it. Existing push, merge and bypass user allowlists can reference the bot ID, subject to current installation coverage and operation permissions.

## Delivery, audit and measurement

| Record | Fields and relationships | Behavior |
| --- | --- | --- |
| Delivery | Existing `HookTask` plus app, installation, account and optional repository identity, event class, subscription/coverage generation or equivalent invalidation marker | Retain immutable payload with installation/account identity and existing outcome/attempt history. Recheck live destination, subscription, scope and suspension for ordinary sends and redelivery. Invalidate pre-suspension ordinary work on resume. Preserve lifecycle snapshots for suspension/deletion after the live installation becomes inaccessible. |
| App audit event | Time, actor, action, affected app/installation/account/key IDs, changed field names, safe diff, repository count and permission vector for issuance | Record registration, key, selection, suspension, lifecycle and issuance mutations with their transaction. Omit credentials, signing material, codes and webhook secrets. |
| Replacement match | Partner/account ID, baseline machine-user ID, replacement installation ID, partner confirmation, installation and deactivation times | Use a fixed partner baseline including unmatched users. Count a distinct baseline user once only when the partner confirms the match and installation precedes deactivation. Restrict reporting to operators. |

Derive live registration and active installation counts from current state. Count hourly issuance from successful issuance events, and derive delivery success rate from completed delivery outcomes over the report window. Aggregate using bounded labels. Index installations by owner and app, deliveries by app and time, audit by event and time, and expiring tokens/codes by expiry for cleanup.
