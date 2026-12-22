# Research decisions

## Request authentication and ACLs

**Decision** — Use a reserved credential prefix and a request-scoped Spring Security authentication with immutable account and credential IDs. Intercept service tokens before human Basic processing in the Jenkins security chain. Restore context in a finally block. Use the existing API-token crumb marker pattern after successful authentication, with a separate POST-only exchange exclusion. Fire `SecurityListener.fireAuthenticated2` once with synthetic user details.

**Rationale** — `BasicHeaderProcessor` participates in remember-me and normal user authentication. `CLIAction` already captures transport auth for HTTP and WebSocket and the CLI can send bearer headers. Recheck liveness at command entry and consult live state for each ACL check, including on open connections. Apply target-aware ACL evaluation to Jenkins, items, jobs, runs and supported plugin targets, preserving the original ACL for human callers. Deny unsupported permissions and targets, including user, agent and controller administration. Review direct `hasPermission2` callers and plugin ACL overrides because the base method cannot universally intercept overrides. Resolve known paths through ungranted ancestors only for the requested authorized descendant, without granting those ancestors Read or Discover.

**Alternatives considered** — A synthetic Jenkins User would involve user storage and ordinary authorization strategies. Granting generic Spring authorities would lack target scope.

## Plugin and configuration integration

**Decision** — Use `TransientActionFactory` for a folder-only Jelly action, a Security-category `GlobalConfiguration`, and a `ManagementLink` for the controller listing. Use checked adapters for active Folders, Credentials and Pipeline Replay plugins and resolve optional permission identifiers only when available. Validate against actual plugin ACL entry points, including credentials stores, before enabling those grants. Use a data-bound, symbol-backed global configuration for issuer and folder-keyed account definitions. Apply folder configuration once items are available and through the same validated service used by interactive edits. Treat JCasC as administrator configuration.

**Rationale** — Folders and Credentials are exercised as plugins by the test reactor. A core dependency would invert that relationship. Explicit declaration ownership permits deterministic reloads while keeping credentials and operational state out of exports.

**Alternatives considered** — Changing the Folders plugin or storing runtime state inside its configuration would couple credential lifecycle to plugin persistence.

## Issuer verification and rule evaluation

**Decision** — Use Nimbus JOSE + JWT as a Maven-managed dependency, with exact configured issuer/audience verification and an explicit asymmetric algorithm allowlist starting with RS256. Use `ProxyConfiguration.newHttpClientBuilder` for bounded HTTPS discovery and JWKS loads. Require returned issuer equality, use administrator-approved JWKS origin, disable redirects, ignore token-supplied key URLs, and enforce bounded network time, document size and verification input. Replace key sets atomically on successful refresh, retain last-known-good keys for a bounded window on failure, and coalesce unknown-key refreshes per issuer with a cooldown. Fetch initial keys before publishing provider configuration. Keep refreshes outside account locks.

**Rationale** — The repository provides proxy integration but no dedicated OIDC verification layer. GitHub supplies `run_id`, `base_ref` and `workflow_ref`. GitLab supplies `pipeline_id`, `ref_type` and a workflow URI whose host/project prefix and ref suffix must be removed. Apply FR-007 without lowercasing or inventing a branch from a non-branch ref. Reject unusable issuer, repository, event or run identity. Treat provider-defined PR variants as pull-request events for the exact-event gate, including GitHub `pull_request_target`. Leave optional fields absent when unavailable and fail any condition that requires them. Compile bounded, full-string star globs and evaluate the first matching rule. Use separate issuer identities in attribution even when repository names match. [GitHub OIDC claims](https://docs.github.com/en/actions/reference/security/oidc) · [GitLab ID token claims](https://docs.gitlab.com/ci/secrets/id_token_authentication/)

**Alternatives considered** — Per-exchange discovery adds latency and load. Hand-written JOSE parsing would duplicate cryptographic validation. Provider-specific repository predicates would prevent one mirrored-repository rule.

## Persistence, concurrency and build provenance

**Decision** — Load versioned per-account XML through Jenkins `XmlFile` and atomic replacement. Serialize account mutations and issuance per account and publish the committed snapshot before acknowledging. Persist a one-way hash for each token. Keep the reusable plaintext only in process memory for the current exchange candidate. After restart, accept existing credentials by hash and issue a new candidate on the next successful exchange. Use a bounded background flush for usage statistics and retain attempt records across orderly restart. Capture the request principal in a dedicated Cause at queue submission, including core HTTP and `BuildCommand` paths, and keep distinct pipeline contexts from coalescing into one attributed build. Preserve the existing `QueueItemAuthenticatorProvider` execution identity.

**Rationale** — The spec requires credential validity after restart and permits equivalent-context reuse. Hash-only recovery supports both the restart requirement and minimizing recoverable secrets. Bounded, batched diagnostic persistence must preserve the last 200 completed attempts. Acknowledge identified exchanges only once their attempt record is durable, using group commit if needed to meet the load target. Keep usage writes independent of authorization. Capture actor, action and time on attributable changes, with pipeline context when present, and use low-cardinality metrics through a core metrics surface that can feed plugin adapters.

**Alternatives considered** — Persisting an encrypted reusable value would restore reuse across restart but expand secret exposure. Relying on `Cause.UserIdCause` would resolve user identities and lose workload context.
