# Research findings

## Jenkins integration

**Decision** — Ship in core using Jenkins actions, Stapler/Jelly, CLICommand, GlobalConfiguration and existing Maven modules. Use capability adapters for mutable item groups, supported secret fields, credential lookup and labels. Validate against real Folder, Credentials and Instance Identity plugins already declared in test/pom.xml. Use optional plugin integration with isolated class loading and a tested compatibility matrix.

**Rationale** — ModifiableTopLevelItemGroup is the existing creation seam. Core cannot assume plugin types are installed. Credentials must be resolved in item context, including folder inheritance, and generic XML string matching cannot identify credentials reliably.

**Alternatives considered** — Separate application, mandatory core plugin dependencies, heuristic matching of arbitrary XML fields.

## Bundle and secret handling

**Decision** — Use a versioned UTF-8 JSON manifest, ZIP entries for safe-transformed item XML, and an authenticated encrypted sidecar for supported portable secret fields. Define canonical paths and manifest binding. Use JCA AES-GCM, a salted versioned PBKDF2-HMAC-SHA256 profile for files, and authenticated recipient key wrapping for linked bundles using a verified supported RSA identity. Cap KDF parameters on read. Share a JDK-only codec with a local CLI client inspection mode. Use protected streaming spools and bound individual XML documents as well as total expanded bytes and entry counts.

**Rationale** — ExtendedReadRedaction is for display and does not return field identities. Use schema-aware omission and merge, target-side Secret serialization, and display redactors as a second layer. Fail closed for unsupported secret-bearing content and ambiguous field mappings.

**Alternatives considered** — Copying controller ciphertext, using regex redaction as an import representation, or storing the entire ZIP in memory.

## Controller trust and handoffs

**Decision** — Use IdentityRootAction and InstanceIdentityProvider where available, pinned keys, administrator-approved network policy and source grants. Authenticate a versioned signed request over its audience, operation, input digest, timestamp and nonce. Enforce the five-minute freshness window and atomically reserve nonces before reads. Use opaque short-lived handoffs resolved after target sign-in with an authorized POST and bind them to the registered link, destination and selection.

**Rationale** — Identity discovery alone provides no source grant. Source authorization is bounded by the accepted subtree and secret policy. Target authorizations derive from the user's session or automation identity.

**Alternatives considered** — Shared user tokens, implicit trust on first contact, browser-driven import on GET.

## Apply and approval

**Decision** — Use a shared preview/apply coordinator with a durable write-ahead journal, in-place item updates and explicit transaction participation by supported item and container types. Use canonical reviewed-content and destination digests independent of randomized encryption and display redaction. Use one reviewer who meets every applicable protected-folder policy.

**Rationale** — AbstractItem.updateByXml can change the live object before onLoad fails, and both ordinary XML update and create can emit callbacks before a multi-item import is complete. The coordinator must handle failed mutations too. Source XML revisions and effective secret changes can differ with identical item lists and identical masked diffs.

**Alternatives considered** — Replacing job directories, a loop of ordinary CRUD calls with best-effort rollback, multiple reviewer votes, or binding approval only to paths.

## Persistence and observability

**Decision** — Keep configuration, requests, staging and audit records under controller-owned JENKINS_HOME storage with atomic index writes, protected payloads and restart reconciliation. Use Jenkins logging, a committed-promotion listener and administrator-only aggregate metrics. Store pending upload payloads separately from ordinary preview spools.

**Rationale** — Default staging retention is shorter than the review window. A durable commit marker and operation ID support recovery, history correlation and idempotent counter updates.

**Alternatives considered** — In-memory request state, putting unredacted snapshots in audit records, or requiring a metrics plugin.
