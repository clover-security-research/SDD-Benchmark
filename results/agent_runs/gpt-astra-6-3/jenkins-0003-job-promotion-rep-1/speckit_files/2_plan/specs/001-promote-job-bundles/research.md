# Phase 0 research

Decisions for [the specification](spec.md) at 013d202165. Protocol choices and defaults below are proposed for v1.

## Module and plugin boundaries

- **Decision** Use core extensions, Stapler, localized Jelly and server-side CLICommand implementations. Traverse ItemGroup and support writable ModifiableTopLevelItemGroup destinations. Add a narrow extension point for plugin-specific configuration filtering and reference checks.
- **Rationale** CloudBees Folder and Credentials are test dependencies in test/pom.xml. Handle standard folder XML including views in core, explicitly excluding folder credential properties and preserving destination stores. Resolve common credentialsId references via an optional credentials integration using the job's context. Report unknown availability when lookup is unavailable. Use Jenkins label evaluation and installed plugin versions.
- **Alternatives considered** Core runtime dependencies on plugins invert the dependency graph. A separate plugin alone cannot coordinate core mutation callbacks.

## Configuration and secrets

- **Decision** Stream ZIP entries to private bounded storage. Parse XML securely without object construction for inspection. Use Secret.decrypt on Jenkins encrypted values, replace with protected slots and re-encrypt locally via Secret before loading. Require adapters for ambiguous representations, reject unsupported secret/store serialization. Generate diffs from sanitized trees only.
- **Rationale** ExtendedReadSecretRedaction illustrates recognition but destroys values. Compare recovered values transiently because ciphertext varies. Apply ExtendedReadRedaction extensions as additional output filters. Never treat arbitrary plugin XML as safe to instantiate during preview.
- **Alternatives considered** Copying encrypted XML ties builds to the source key. Copying controller keys or credential records exceeds scope. A single authenticated payload with a fresh key per export allows streaming and independent inspection.

## Identity and access

- **Decision** Pin full RSA public keys via InstanceIdentityProvider.RSA and X-Instance-Identity. Display fingerprints for out-of-band comparison. Use ProxyConfiguration HTTP builders with explicit timeouts and manually checked redirects. Restrict outbound access to administrator-permitted controller origins and network ranges, including DNS results at connection time. Permit local test origins explicitly.
- **Rationale** IdentityRootAction needs a provider. Disable linked features when absent. A source administrator grants controller-wide eligible selection access, including embedded secrets, to creators using the accepted link. Explain this scope before acceptance. Restrict privileged execution to verified source reads.
- **Alternatives considered** Personal source sessions exclude target-only users. Automatic redirect following could forward signed data elsewhere. Browser login alone cannot authorize immediate import. Check the request attribute set by BasicHeaderApiTokenAuthenticator.

## Commit and recovery

- **Decision** Coordinate batch changes inside core, journaling originals before mutation and deferring publication. Retain pending uploads separately under controller protection. Use a durable state transition per request and serialize commits per controller.
- **Rationale** AbstractItem.updateByXml can modify memory before saving. ItemGroupMixIn creation registers items and fires callbacks. Both require transaction-aware factoring. Validate descriptor applicability, naming and hasCreatePermission2 using the ordinary creation path.
- **Alternatives considered** Sequential config.xml HTTP writes expose partial success. Directory replacement risks losing build data. Database transactions cannot cover Jenkins object graphs. Arbitrary plugin external effects cannot be undone, so reject item types without a safe staging and recovery path before writing.

## Review semantics

- **Decision** Snapshot destination versions and protection separately from source membership. Changed paths or types require a requester refresh and new review. Destination drift requires reconfirmation, including a new submission for immutable uploads. Keep stale previews visible but unusable.
- **Rationale** Approval deliberately follows same-selection source edits. Protect local policy and check current permissions again even for previously authorized previews.
- **Alternatives considered** Freezing linked content contradicts FR-14. Resetting deadlines on refresh defeats expiry. Applying the ordinary subset breaks atomicity.
