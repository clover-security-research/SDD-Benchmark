# Data Model: Gitea Apps

This model uses XORM records in the existing Gitea database. User and organization accounts both reference the existing user table; account type determines owner checks.

## App

An integration registered by a user or organization.

- Identity: ID, client ID, instance-unique slug, name, description, homepage URL, logo storage reference.
- Ownership: owner user ID, owner account type, persistent bot user ID.
- Access configuration: public/private visibility, callback URI set, permission map, subscribed event set. Permissions cover metadata, contents, issues, pull requests, commit statuses/checks, releases, packages, and organization members; metadata is always read, organization members are read-only, and other categories allow none/read/write.
- Webhook configuration: delivery URL, encrypted signing secret, active flag.
- Lifecycle: active, instance-suspended, or deleted state; created/updated/deleted timestamps and suspending administrator.
- Validation: unique slug and client ID; owner must be a user or organization the registrant may manage; the configured per-owner app maximum is checked transactionally; public/private and permissions must be valid; callback URI values are unique and exact-match allowlisted.
- Relationships: one bot user, many keys, installations, user authorizations, and deliveries.

App deletion is soft deletion. Its bot user and historical deliveries remain identifiable, while keys and installations stop authenticating. Keep the slug reserved so historical activity cannot be attributed to a later app with the same identity.

## AppKey

An asymmetric key registered to one app.

- Fields: ID, app ID, public key, fingerprint, created timestamp, revoked timestamp.
- Validation: at most two unrevoked keys per app, enforced transactionally; fingerprint unique per app; revoked keys cannot authenticate.
- Secret handling: the private key is generated for the user once and is not stored in this record.
- Relationship: belongs to one App.

## Installation

An app's approved access relationship with a user or organization account.

- Fields: ID, app ID, account user ID, installer user ID, repository selection mode (all or selected), granted permission snapshot, status (active, suspended, or uninstalled), created/updated timestamps, suspended/removed timestamps and actor.
- Validation: unique active app/account installation; installer or changing actor must own the installation account; private apps install only on the app owner's account.
- Relationships: one App, one account, selected InstallationRepository rows when selection mode is selected, many installation credentials and event deliveries.
- All-repository mode resolves the account's current repositories, so repositories created later are included. Selected mode reads the explicit join rows.

## InstallationRepository

The selected repository set for an installation.

- Fields: installation ID, repository ID, added timestamp.
- Validation: unique installation/repository pair; repository must belong to the installation account when selected; deletion or transfer removes effective access.
- Relationship: joins Installation and Repository.

## AppAccessCredential

A short-lived credential for one installation, issued after app authentication.

- Fields: ID, app ID, installation ID, bot user ID, salted token hash, token suffix, immutable permission snapshot, created/expiry/revoked timestamps.
- Validation: expires within one hour; requested permissions and repository set must be subsets of the current installation grant; raw credential is shown only at issuance.
- Relationships: belongs to one App and Installation; credential repository rows record the exact repository grant snapshot, including when the app requested all repositories.
- Request checks: credential lookup verifies token hash and expiry, then loads current app/installation lifecycle state. Permission changes affect newly issued credentials; existing credentials use their snapshot until expiry. App or installation suspension/removal and explicit revocation reject them immediately.

## AppAccessCredentialRepository

Repository grant snapshot for an installation credential.

- Fields: credential ID, repository ID.
- Validation: unique credential/repository pair; every row must be covered by its installation at issue time.
- Relationship: joins AppAccessCredential and Repository. A token issued for an all-repository installation snapshots the eligible repositories at issuance; later-created repositories are included in subsequent credentials. This allows earlier credentials to retain their prior grant only through their remaining lifetime.

## AppUserAuthorization

A user's authorization for an app to act on their behalf.

- Fields: ID, app ID, user ID, linked OAuth2 application ID and grant ID, created/revoked timestamps.
- Validation: one active grant per app/user pair; redirect destinations must match a registered callback exactly; user access and app installation access are intersected on every request.
- Relationship: joins App, User, and the existing OAuth2 grant. The OAuth provider continues to own authorization codes and refresh state.
- Lifecycle: access tokens expire after eight hours; refresh is accepted only for up to 30 days; revocation removes the app association and rejects subsequent requests.

## ManifestExchange

A single-use handoff from confirmed manifest setup to the app developer.

- Fields: ID, app ID, hash of random exchange code, callback URI, encrypted temporary private-key payload, created/expiry/consumed timestamps.
- Validation: code expires after ten minutes; consumption is conditional and atomic; an expired or consumed code returns no credential material.
- Lifecycle: generated only after the user confirms the review; exchange discloses the app ID and initial private key once, then clears temporary private-key material.

## InstallationRequest

A repository administrator's request for organization owners to install an app.

- Fields: ID, app ID, organization user ID, repository ID, requesting user ID, status (pending, accepted, declined, cancelled), created/updated timestamps, resolved by user ID.
- Validation: no app access is granted by a pending request; only organization owners can accept or decline.
- Relationship: references App, organization, Repository, and requesting/resolving Users.

## AppDelivery

An app webhook delivery for one installation.

- Fields: ID, app ID, installation ID, event type, event/delivery ID, payload body, status, attempt count, last HTTP status, response summary, created/updated/delivered timestamps, next-attempt time.
- Validation: normal events require the app subscription; installation lifecycle events are always queued; suspended/uninstalled installations are checked again before network send; redelivery reuses the saved payload and event identity while recording a new attempt.
- Relationships: belongs to App and Installation; retained for the configured recent history period.

## CheckRun

A check result published by an app for a repository commit.

- Fields: ID, repository ID, commit SHA, app ID, bot user ID, name, external ID/URL, status, conclusion, title/summary, started/completed timestamps.
- Validation: app must hold check write permission for the target installation and repository; updates must refer to a check run created by the same app; status transitions follow queued/in-progress/completed; only completed successful runs satisfy a required check.
- Relationships: belongs to App, bot User, Repository, and commit; eligible names are available to repository required-status selection.

## Important state transitions

- App: active → instance-suspended → active; active or suspended → deleted.
- Installation: active ↔ suspended; active or suspended → uninstalled. Uninstall is terminal.
- AppKey: active → revoked. Revocation is terminal.
- AppAccessCredential: active → expired or revoked. Expiry and revocation are terminal; suspension/removal is an external immediate deny condition.
- InstallationRequest: pending → accepted, declined, or cancelled.
- AppDelivery: queued → delivering → delivered or failed; a failed delivery may be queued again for redelivery.
- CheckRun: queued → in-progress → completed with a conclusion.
