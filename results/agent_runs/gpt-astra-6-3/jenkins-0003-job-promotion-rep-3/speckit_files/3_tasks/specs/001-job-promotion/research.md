# Phase 0 decisions

## Core integration

**Decision** Use core Java extensions, Jelly and server-side CLICommand implementations. Traverse readable ItemGroup children and create through ModifiableTopLevelItemGroup. Supply a core adapter for ordinary mutable folders and jobs, with extension points for provider-specific fields and reference resolution.

**Rationale** In test/pom.xml, cloudbees-folder, credentials and instance-identity are harness dependencies. Keep core independent of plugin classes. Exercise real plugin fixtures in the harness. Use descriptor metadata and scope-filtered credential lookup where available. Report unknown resolution separately.

**Alternatives considered** Hard dependencies invert the plugin relationship. Blind recursive copying also includes computed children that cannot be created manually.

## Configuration fidelity

**Decision** Follow AbstractItem.writeConfigDotXml and ExtendedReadRedaction for restricted reads. Map authorized hudson.util.Secret fields to protected slots before transport. Require provider coverage for custom secret formats and reject unsafe representations. Compare normalized XML with decrypted slot equality inside the service only.

**Rationale** Local ciphertext changes on serialization. Raw byte comparison would make repeated imports appear changed. Treat plugin redactions as opaque and require explicit replacement or safe preservation.

**Alternatives considered** Copying controller keys compromises unrelated data. Replacing every masked string loses literal values.

## Commit boundary

**Decision** Refactor the shared mutation paths in hudson/model/AbstractItem.java and ItemGroupMixIn.java to participate in a scoped transaction with durable before-images and deferred events. Require reversible provider behavior.

**Rationale** updateByXml can mutate before onLoad completes. createProjectFromXML alone does not cover all descriptor checks. AtomicFileWriter protects one file. BulkChange alone cannot undo live mutations.

**Alternatives considered** Recreating existing jobs loses continuity. Staging alone misses late load failures.

## Controller transport and persistence

**Decision** Use InstanceIdentityProvider.RSA key pairs, JCA envelopes and ProxyConfiguration with explicit per-hop checks. Require identity for linked operations. Offline exports without an identity use a persistent promotion-only signing identity marked offline in the manifest. Use restricted controller files and Jenkins confidential keys for staged material.

**Rationale** The provider can return null. Local files support restart and disconnected review. A source fingerprint from a file is provenance, never automatic trust.

**Alternatives considered** Shared user tokens couple controllers to personal accounts. Temporary uploads cannot reliably survive review. Automatic redirects skip destination validation.
