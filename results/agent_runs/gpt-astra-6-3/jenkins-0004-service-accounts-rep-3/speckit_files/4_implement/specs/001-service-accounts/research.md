# Phase 0 decisions

All design questions are resolved for planning. These choices use the local checkout as the baseline.

## Folder integration and adoption

**Decision** Use a core registry exposed by a security-category GlobalConfiguration with a stable Symbol and nested data-bound lists keyed by owner path. Attach a TransientActionFactory to Items implementing ItemGroup, excluding jobs. Resolve optional permission IDs through the installed permission registry.

**Rationale** CloudBees Folder is a test dependency in test/pom.xml. Core can serve both folder UI and JCasC without importing plugin classes. Resolve declarative references after items load, keeping unresolved entries inactive. Treat reload as reconciliation by stable identity with explicit removal and common validation.

**Alternatives considered** A FolderProperty would introduce a reverse dependency. Matrix rows cannot express rule ceilings or run identity.

## Identity and enforcement

**Decision** Reserve canonical IDs through the realm IdStrategy and User mapping under one creation lock. Use a marked User and a dedicated Spring Authentication carrying opaque record IDs. Reject ambiguous realm lookups, ordinary login, impersonation, token properties and user edits for reserved identities.

**Rationale** User.getById supports attribution. User.impersonate2 and normal API tokens would introduce unrelated authorities. CLI.java already supports both credential flags and CLIAction passes transport authentication to CLICommand.

**Alternatives considered** BasicHeaderAuthenticator alone misses Bearer. AccessControlled defaults alone miss direct ACL calls. Wrap resource ACLs and guard strategy access centrally, including creation overloads.

## Verification

**Decision** Add a pinned, dependency-reviewed Nimbus JOSE + JWT core dependency for JWS verification. Use ProxyConfiguration.newHttpClient with bounded HTTPS discovery and JWKS requests, no redirects, exact issuer checks and no token-directed key URLs. Allow RS256 with compatible signing keys initially. Reject ambiguous keys, unsupported algorithms and unavailable fresh keys.

**Rationale** A library handles signature parsing while Jenkins controls network policy. Cache immutable keys per issuer for one hour, coalesce refresh and rate-limit repeated unknown-key misses. Validate discovery before publishing changes.

**Alternatives considered** Handwritten JOSE parsing increases maintenance. Library-default remote retrieval may bypass controller proxy settings.

## Durable state and concurrency

**Decision** Use atomic Jenkins XML configuration snapshots and a separate versioned per-account journal with durable batched commits, periodic compact snapshots and ordered replay. Persist only static verifiers. Protect reusable exchange values with hudson.util.Secret and store independent verifiers for lookup.

**Rationale** Returning the same Bearer after restart requires recoverable exchange material. Serialize equivalent issuance with a keyed future after independent verification, recheck policy version before commit and publish only after durability. Keep network calls outside locks.

**Alternatives considered** Memory-only caching breaks restart continuity. User.save per request breaks the traffic budget. Whole-history rewrites serialize unrelated matrix jobs.
