# Research and design decisions

## Authorization and identity

**Decision.** Share a credential-aware policy service across REST, Git HTTP, LFS and packages. Resolve the resource and operation explicitly, then evaluate current coverage and the credential's grant. Use dedicated user rows for bot attribution, with interactive sign-in, ordinary credential issuance and seat counting disabled.

**Rationale.** A user row lets existing records and branch protections identify the bot while the app credential still carries its installation boundary. GitHub separates app JWTs from installation credentials and GitLab scopes bot credentials to projects across API and Git HTTPS. [GitHub Apps API](https://docs.github.com/en/rest/apps/apps) · [GitLab project access tokens](https://docs.gitlab.com/user/project/settings/project_access_tokens/)

**Alternatives considered.** Ordinary PATs or collaborator membership would allow other authentication paths to bypass installation policy. Putting policy only in REST would omit Git HTTP, LFS and registry paths.

## Current coverage and approval

**Decision.** Use opaque, hashed installation tokens with issuance-time repository and permission snapshots. Check current installation status, repository owner and coverage on every request. Increment an installation access generation on suspension and removal and an app generation on site suspension. Restore only permits newly issued installation tokens. Removing a repository invalidates its coverage generation so re-adding it cannot reactivate an old token for it. New credentials use the latest approved grants and applied reductions. Existing installation tokens may retain reduced levels until expiry.

**Rationale.** The database supplies durable revocation across processes. Current coverage and versioned membership preserve the cutoff even across transfers or rapid removal and re-addition. Account-level organization membership access is separate from repository access.

**Alternatives considered.** Stateless bearer claims alone cannot enforce the required cutoff. Reissuing all credentials after each normal grant edit would interrupt unaffected integrations.

## Delegation and attribution

**Decision.** Reuse authorization-code flows with a linked app OAuth client and explicit app grant identity. Use rotating, hashed refresh credentials, exact callback matching and current consent and installation checks. Resolve each delegated repository operation against the user's actual permission and the current installation grant. Record app ID alongside the existing actor for each supported contribution.

**Rationale.** The OAuth handlers and consent pages already represent the browser flow. Separate app grant semantics preserve existing OAuth2 operations and allow durable attribution after deletion.

**Alternatives considered.** A standalone consent system duplicates OAuth behavior. Impersonating the installation bot loses user attribution.

## Delivery

**Decision.** Route app events from the existing webhook notifier to installation-aware hook tasks. Recheck eligibility before claiming a dispatch or retry. Serialize ordinary dispatch authorization and suspension through shared database state. An attempt already admitted may finish. Use durable lifecycle enqueue state and stable delivery IDs for retries. Lifecycle eligibility uses the committed transition and enabled destination.

**Rationale.** Existing signing, sender and history machinery can carry installation metadata. Queue-time filtering alone would allow stale pending events after access changes.

**Alternatives considered.** Creating a webhook per installation duplicates configuration and makes app-wide delivery history harder. A separate queue duplicates retry operations.

## Manifest and logo

**Decision.** Bind a short-lived manifest preview to the owner's session and require a CSRF-protected confirmation. Atomically create the app and conversion record, storing the conversion code digest and an encrypted credential envelope for at most ten minutes. Consume it once with a conditional update and remove it on redemption or expiry. Reuse local avatar storage and outbound host policy primitives with a dedicated app-logo source allowlist for approved internal destinations.

**Rationale.** Confirmation and exchange are separate HTTP requests, so the generated private key requires temporary protected storage. Logo downloads require validation at connection time and on every redirect, with bounded transfer and decode before local publication.

**Alternatives considered.** Holding the private key in process memory breaks multi-process exchange. Serving remote logos leaves clients dependent on the external source.

## Branch rules and operations

**Decision.** Keep existing branch policy semantics and extend selectors to covering app bots. Add a basic check run model keyed to repository, commit and app, and a typed branch requirement so similarly named manual statuses cannot satisfy an app requirement. Reuse audit actions and existing metrics exposure with aggregate counts and no app- or token-level labels.

**Rationale.** The existing commit-status merge gate is the integration point, while app identity and check lifecycle need their own persisted fields.

**Alternatives considered.** Encoding runs as legacy commit status strings discards ownership and state. A separate merge evaluator would duplicate branch enforcement.

## Package repository scope

**Decision.** For scoped credentials, use the registry's repository association as the authorization boundary. An app may publish a new package only through a flow that establishes its authorized repository association before exposing the package. Reject owner-wide, unlinked or unsupported registry operations for these credentials.

**Rationale.** Registry URLs typically name the owning account. Checking the account alone would widen a selected-repository token's access.

**Alternatives considered.** Treating account-wide package scope as an installation grant would violate repository narrowing. Disabling packages for all apps would omit a required transport.
