# Data Model: Service Accounts and Keyless Pipeline Access

## Persistence Overview

Persist service-account configuration as a core Jenkins global configuration record. Use a stable internal account key and resolve the owning folder from its Jenkins full name. The externally displayed account identifier is derived from the current owning-folder full name and account-local name. Folder rename updates the owner reference and derived identifier; folder deletion removes the account and invalidates its credentials.

Persisted security records are controller-only configuration. Never persist a plaintext static or exchanged Jenkins credential. Retain static token verifiers as hashes, protect reusable exchanged credential material with encryption, and encrypt retained source identity tokens. Apply normal Jenkins secret redaction to serialized/configuration views and logs.

## Entities

### Identity Provider

Represents one administrator-registered GitHub Actions or GitLab CI issuer.

Fields:

- Stable provider ID.
- Provider type: GitHub Actions or GitLab CI.
- Display name.
- Exact issuer URL.
- Discovery document URL, JWKS URL, and supported signing key metadata obtained from validated issuer discovery.
- Cache state and last successful refresh time; not administrator-authored trust data.
- Creation and last-update timestamps and actor.

Relationships:

- One provider can validate many exchange attempts.
- Provider type selects claim normalization rules.
- Provider removal prevents new exchanges and marks its historical attempts as referring to a removed provider.

Validation:

- Provider type must be supported.
- Issuer must be an absolute HTTPS URL with no user-info or fragment.
- Issuer must be unique after URI normalization.
- Discovery/JWKS locations must be derived from the registered issuer metadata and validated before use.
- Provider metadata fetches use Jenkins proxy settings, finite timeouts, bounded response sizes, and fail-closed validation.

### Service Account

Represents a noninteractive automation identity owned by a folder.

Fields:

- Stable internal account ID.
- Owning folder full name.
- Unique account-local name.
- Derived external identifier formed from the owning folder full name and local name.
- State: enabled or disabled.
- Ordered folder grants.
- Ordered trust rules.
- Static credential metadata.
- Creator, creation time, last updater, and last update time.
- Last-used time.

Relationships:

- Exactly one owning folder.
- One or more ordered folder grants; the first is always the owning folder grant.
- Zero or more trust rules.
- Zero or more static credentials.
- Many exchange attempts.

Validation:

- Local name is unique within its owning folder; identical names in different folders are permitted.
- Account has no password and no interactive sign-in.
- The owning-folder grant is first, required, and cannot be removed.
- Every grant points to a resolvable folder/item group.
- Deleting or disabling the account prevents all subsequent static and exchanged credential authentication.
- Only the owning-folder owner or a Jenkins administrator may mutate the record. Folder readers may inspect it.

State transitions:

- Created as enabled with owner-folder grant.
- Enabled may transition to disabled; disabled may transition to enabled.
- Enabled or disabled may transition to deleted.
- Disabled/deleted credentials are denied on subsequent authentication checks.

### Folder Grant

Represents the item permission set granted to the service account on a folder and its descendants.

Fields:

- Folder full name.
- Ordered or stable set of supported item permissions.
- Supported run permissions where applicable.
- Optional credential-view permission only when that capability is installed.

Relationships:

- Belongs to exactly one service account.
- A service account has an ordered list of grants, with its own folder first.

Validation:

- Only supported item read, discover, build, cancel, workspace, configure, create, delete; supported run update, delete, replay, artifact; and optional supported credential-view permissions may be selected.
- Administrative/global permissions cannot be included.
- The saving actor must hold each selected permission on the corresponding folder; reject the entire update and identify missing permissions otherwise.
- Trust-rule scope limits may select only folders and permissions already present in the account grants.
- Runtime authorization checks folder ancestry and permission implications while keeping the resulting permission within the service-account grant.

### Trust Rule

Represents an ordered policy for exchanging a provider identity token for a Jenkins credential.

Fields:

- Stable rule ID and display name.
- Position in the account's configured order.
- Required normalized repository condition.
- Optional exact or glob conditions for repository, branch, environment, event, and workflow.
- Optional narrower ordered folder grants.
- Credential lifetime.
- Creator, creation time, last updater, and last update time.

Relationships:

- Belongs to one service account.
- Applies to normalized claims from any supported provider when values match.
- Produces an effective scope that is a subset of its account's scope.

Validation:

- Repository condition is required and cannot be blank.
- Empty optional conditions are ignored.
- Glob matching is case-sensitive; only ordinary asterisk wildcard semantics are supported.
- Evaluate rules in saved order and select the first matching rule.
- Rule lifetime is at least 15 minutes and no greater than the controller maximum.
- Controller maximum is configurable between 15 minutes and 24 hours and defaults to 12 hours.
- Pull-request/merge-request events require an explicit matching event condition; a branch condition alone does not authorize them.
- A rule cannot grant a folder or permission absent from its account scope.

### Static Credential

Represents a named long-lived API credential for scripts and integrations.

Fields:

- Stable credential ID.
- Name unique within the account.
- One-way token verifier.
- Creation time.
- Expiration timestamp.
- Last-used time and usage count.
- Revocation state.

Relationships:

- Belongs to one service account.
- Authenticates as the service account and is limited by its current account scope.

Validation:

- Expiration must be no more than 90 days after creation and must be in the future.
- Token plaintext is returned only in the successful creation response and is not recoverable later.
- Name conflicts are rejected.
- Disabled account, revoked token, deleted account, and expired token are rejected during authentication.

### Exchanged Credential

Represents a reusable, short-lived credential issued after a trust-rule match.

Fields:

- Stable issuance ID.
- Service-account ID.
- Matched trust-rule ID and rule version/snapshot.
- Provider ID.
- Source-token identifier or keyed token fingerprint used for retry reuse.
- Effective folder/permission grants at issue time.
- Encrypted reusable credential material or equivalent controller-protected verifier material.
- Issue and expiry timestamps.
- Pipeline attribution fields available from the normalized/source claims.
- Revocation state.

Relationships:

- Belongs to one service account and one provider.
- Is created by one matching trust rule.
- May be referenced by repeated exchanges of the same still-valid source identity token.

Validation:

- Expiry is bounded by both the rule lifetime and the configured controller maximum.
- The stored scope snapshot cannot exceed the account scope at issue time. At authentication, intersect it with the account's current scope so later scope reductions take effect immediately and later scope increases do not widen an existing credential.
- Authentication rechecks account enabled state and token expiration, so disabling the account invalidates active credentials immediately.
- A credential remains valid across controller restart until expiry or account disablement.
- Rule changes do not widen already-issued credentials. They continue to use their stored effective-scope snapshot, further limited by the current account scope, until expiry; account disablement is the immediate full revocation control.

### Exchange Attempt

Represents one exchange or rule-test evaluation for diagnostic history.

Fields:

- Attempt ID and timestamp.
- Account identifier.
- Provider ID/type when recognized.
- Outcome: issued, denied, invalid token, or test-only.
- Encrypted received identity token for retained history.
- Raw verified/unverified claims as safe structured data.
- Normalized repository, branch, environment, event, workflow, and run identifier when available.
- Matched rule ID/name when applicable.
- Per-rule mismatch reasons.
- Nonsecret validation failure category.
- Issued credential reference when issued.

Relationships:

- Belongs to one account.
- May refer to a provider, trust rule, and exchanged credential.

Validation and retention:

- Keep only the newest 200 attempts for each account; remove older entries after appending a new record.
- Persist raw token only as encrypted data. Expose it in history only to users with folder read access, as required by the feature specification.
- Do not put raw identity tokens or Jenkins credentials in log messages, metrics labels, error strings, or URLs.
- Rule-test records never reference or create an exchanged credential.

### Service-Account Build Attribution

Represents the account and pipeline source associated with a Jenkins build started with a service-account credential.

Fields:

- Service-account ID and display identifier at build start.
- Credential type: static or exchanged.
- Provider, normalized repository, branch, workflow, and run identifier when available.
- Matched rule name for exchanged credentials.

Relationships:

- Attached to the build record/cause metadata.
- Resolved from the authenticated service-account context at queue/build start.

Validation:

- Persist attribution in build metadata so it survives controller restart.
- Do not include credential plaintext or source identity token.
- Omit unavailable source claims rather than synthesizing values.

## Cross-Entity Invariants

- Service-account identity and authorization do not inherit permissions from a human Jenkins user or external human security-realm group.
- Every service-account authentication has an enabled account, a valid credential, and an effective scope.
- Effective scope is always the intersection of account scope and (for exchanged credentials) the matched rule's narrower scope.
- The root controller audience check and provider signature/time validation precede trust-rule matching.
- Trust-rule evaluation is ordered and stops at the first complete match.
- Account/rule/credential changes record actor, changed fields, and timestamp.
- Folder deletion removes its owned accounts; folder rename updates owner paths and derived identifiers while preserving stable internal references.
