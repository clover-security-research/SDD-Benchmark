# Data Model

All classes in `jenkins.security.serviceaccount`. Persisted with XStream (`XmlFile`), fields not shown are transient caches.

## ServiceAccount (per folder, `<folderRoot>/service-accounts/<uuid>/account.xml`)
| Field | Type | Rules |
|---|---|---|
| uuid | String (UUID) | immutable; embedded in tokens |
| name | String | unique in folder; `[A-Za-z0-9._-]{1,64}`; no `/`; rename not supported |
| id (derived) | String | `<folder fullName>/<name>` |
| enabled | boolean | default true |
| scope | List<Grant> | non-empty; index 0 is always the owning folder |
| rules | List<TrustRule> | ordered; first full match wins |
| createdBy, createdAt | String, long | |
| changeLog | List<ChangeEntry> | who/what/when, bounded (1000) |
State: Enabled ⇄ Disabled → Deleted (directory removed). Deleting ends all tokens (uuid gone).

## Grant / Scope
Grant = (folderFullName: String, permissions: Set<Permission id>). Permissions ⊆ OfferedPermissions (Item/Read, Discover, Build, Cancel, Workspace, Configure, Create, Delete; Run/Update, Delete, Replay, Artifacts; Credentials/View if present). Validation on save: folder exists (else flagged, grants nothing); saver holds every permission in every folder (FR-008). Effective permission = in-or-implied by a grant whose folder is an ancestor-or-self of the item.

## StaticToken (`tokens.xml`)
id, name, sha256Hash, createdAt, expiresAt (≤ 90 d), revoked, usage { lastUsed, count } (`usage.xml`, flushed ≤ once/minute, never on the request path synchronously). Value shown once.

## ExchangedToken (not persisted; self-contained)
Payload: v, accountUuid, ruleId, issuedAt, expiresAt, scope (grants), provider, repository, branch, workflow, runId, claimsDigest. Valid iff MAC ok ∧ now < min(expiresAt, issuedAt+max) ∧ account live/enabled ∧ rule exists and still matches stored normalized claims; effective scope = token ∩ account ∩ rule.limitTo.

## WorkloadIdentityProvider (global config)
displayName, issuerUrl (unique, https), type ∈ {GITHUB_ACTIONS, GITLAB_CI}, cached JWKS (kid → key, fetchedAt, lastError), lastRefreshAttempt. Presets: `https://token.actions.githubusercontent.com`, `https://gitlab.com`.

## TrustRule
id (uuid), name, conditions {repository (required), branch, environment, event, workflow}: each exact or glob, empty ignored; providers: Set<issuer> (empty = all); limitTo: List<Grant> (⊆ scope at save and use); lifetime (15 min … controller max, default 1 h). Validation per spec Edge Cases.

## NormalizedClaims
repository, branch, environment, event (`isPullRequest`), workflow + provider issuer, runId, rawClaims (map).

## ExchangeHistoryEntry (`history.xml`, ring of 200)
time, providerIssuer, result {ISSUED, REUSED, NO_MATCH, DISABLED, …}, matchedRule?, perRuleReasons, normalized, raw claims, rawIdToken, idTokenExp.

## ControllerSettings
maxTokenLifetime (default 12 h, 15 min–24 h), providers.

## Relationships
Folder 1—* ServiceAccount; ServiceAccount 1—* StaticToken, 1—* TrustRule, 1—≤200 HistoryEntry; TrustRule *—* Provider (restriction); ExchangedToken *—1 TrustRule.
