# Research: Job Bundle Promotion

## Decisions

### Place the feature in Jenkins core with generic item-group support

**Decision**: Put the shared promotion engine, models, persistence, HTTP/Stapler adapters, and server-side CLI commands in `core/src/main/java/jenkins/promotion`. Operate on Jenkins `Item` and `ItemGroup` capabilities. Define a small promotion-container contract for item groups that need folder-scoped source-link and protection behavior; folder providers implement it.

**Rationale**: Jenkins core owns the generic item, ACL, Stapler, and CLI extension APIs. `ItemGroup` is the generic container abstraction, while concrete folder implementations are supplied by plugins. `ItemGroupMixIn` already implements destination-native item creation, and `AbstractItem.updateByXml` updates an existing item object and persists changes without replacing its item directory. The repository does not contain a folder implementation to depend on.

**Alternatives considered**: Depending directly on the CloudBees Folders class would add a plugin dependency to core and exclude other item-group implementations. Putting the complete feature in a plugin would not satisfy this repository's core-level UI/API/CLI scope. A capability interface preserves plugin ownership of folder-specific behavior; the folder provider must implement the adapter for complete protected-folder UI support.

### Treat item config XML as the portable configuration source, not item directories

**Decision**: Serialize permitted item configuration and manifest metadata into a versioned archive. Create items through each destination `ItemGroup`'s normal API and update existing items through the live object's XML update path. Do not copy source roots, build directories, workspaces, next build numbers, or build history.

**Rationale**: Jenkins stores job configuration separately from run data. The existing update path verifies the same item type, reloads the existing object, reserializes secrets, and fires item update notifications. Destination-native creation gives new jobs their normal initial state.

**Alternatives considered**: Copying an entire source directory could overwrite destination build data and workspace state. Replacing an existing item object would lose its existing identity and runtime data. Translating every item type into a new universal schema would duplicate Jenkins' extensible XStream item configuration model.

### Use Jenkins permission and lifecycle APIs at each source and destination boundary

**Decision**: Check source read/configuration permissions during export and source-side linked reads; check destination `Item.CREATE` for creates and `Item.CONFIGURE` for updates/protected-container configuration; check read permission for previews/history. Repeat checks at apply, refresh, and approval time. Use normal Stapler POST/crumb protections and the current authenticated Jenkins user for attribution.

**Rationale**: Destination permissions must remain equivalent to direct Jenkins item operations. Jenkins security guidance requires permission checks on web methods that mutate state or disclose protected data. API tokens and interactive sessions already have supported authentication and CSRF rules.

**Alternatives considered**: Running imports as SYSTEM would bypass destination authorization. Trusting a submitted requester name would allow identity spoofing. A separate role system would duplicate the existing ACL model.

### Encrypt bundle secrets separately and re-protect them at the destination

**Decision**: Encode recognized `hudson.util.Secret` values using a secret-export codec registry; keep readable item configuration and manifest free of secret values. Store secret payloads in a separate authenticated-encryption envelope using a versioned passphrase KDF/cipher format, random salt and nonce. For linked transfer, protect the transfer with the mutually accepted controller link. On import, create destination `Secret` objects and let Jenkins serialize them using the destination controller's own confidential store. Exclude credentials-store values and report credential IDs only.

**Rationale**: Jenkins `Secret` storage is controller-local and is not a portable encryption format. Credentials are managed by a separate store and must not be exported. Separating the secret payload allows operations staff to inspect manifests/config metadata without reading secret text.

**Alternatives considered**: Copying `Secret` encrypted strings would fail across controllers and can expose ciphertext that is not portable. Exporting plaintext in config XML or logs violates the specification. Copying credential values would bypass the credential store's ownership and permission model. New cryptography dependencies are unnecessary for the initial design because Java's standard cryptography providers support authenticated encryption and password-based key derivation; parameters will be versioned and security-reviewed before implementation.

### Use a mutually accepted, scoped controller link for linked promotion

**Decision**: Pair controllers using a one-time authenticated setup exchange that displays and verifies both controller identities. Persist peer credentials using Jenkins confidential storage. Require HTTPS with normal certificate validation, use Jenkins' configured proxy-aware HTTP client, prohibit redirects and URL user-info, restrict calls to fixed protocol endpoints, bound response size/time, and allow the source administrator to scope each trusted destination to source roots.

**Rationale**: The source must permit a destination service to browse/export selected configurations without requiring each destination user to have a source account. Explicit source-admin acceptance and root scope make that service authority visible and bounded. Jenkins provides outbound HTTP conventions and configurable proxy handling. Official [Jenkins security guidance](https://www.jenkins.io/doc/developer/security/misc/) warns against unsafe remote URL behavior and protected data exposure.

**Alternatives considered**: Reusing user credentials would contradict the source-account requirement and make automation depend on source accounts. Anonymous source export would expose job configuration. Trust-on-first-use without explicit acceptance would not meet FR-012. Disabling TLS checks or following redirects would undermine peer identity.

### Model promotion as an in-place, preflighted transaction with compensating rollback

**Decision**: Stage and validate all entries, bind each preview to a digest and selected item list, snapshot affected destination configurations, then apply under deterministic per-path locks. Roll back updated configurations and remove newly created items if a later item fails; leave destination-only items alone. Persist history only after every item commits.

**Rationale**: Jenkins item updates are individually persisted rather than part of a database transaction. A feature-level transaction must therefore use preflight plus before-state snapshots and compensating operations. The staged snapshot also supports review and rollback without replacing runtime item data.

**Alternatives considered**: Applying entries as they are read permits partial imports. Copying source directories to enable a file-level swap risks erasing build data/workspaces. A database transaction is not available for Jenkins item storage. External listeners may have side effects beyond config files; rollback guarantees apply to feature-managed item state, and any rollback failure must be surfaced clearly.

### Persist protected requests, links, settings, history, and measurements separately

**Decision**: Use `GlobalConfiguration` for instance limits and system-level link metadata; use an encrypted staging store for pending bundle content; persist folder-scoped settings through the promotion-container contract; attach history to stable item identity and update references on rename/delete. Record request state and history using explicit model versions, and expose a post-commit audit extension event and FR-021 metrics.

**Rationale**: Jenkins already persists global settings through descriptor configuration and reports item create/update/rename/delete through lifecycle listeners. Requests need durable state and explicit expiry; the staged bundle must remain protected and bounded.

**Alternatives considered**: Storing all feature records in each job's config would create noisy item configuration edits and make nested folder settings dependent on one folder implementation. Relying only on general logs would not provide per-item, permission-filtered history. Unbounded request staging would violate the configured retention and size controls.

### Share service behavior between UI, HTTP API, and CLI

**Decision**: Implement a single service layer. Stapler endpoints/actions and `CLICommand` implementations only parse inputs, enforce request-level protections, and map service results to responses. Define versioned HTTP and CLI contracts in this feature's `contracts/` directory.

**Rationale**: Jenkins uses Stapler for web actions and server-side `CLICommand` extension implementations in core. A shared service prevents automation from skipping preview, ACL, approval, or audit rules.

**Alternatives considered**: Separate implementations would drift in permission and approval behavior. Putting server command implementations in `cli/` would conflict with the repository's client-protocol module structure.

## Resolved Technical Unknowns

| Unknown | Resolution |
|---|---|
| How are existing items updated without losing destination history/workspace? | Update the existing item through `AbstractItem.updateByXml`; never replace its root directory. |
| How are jobs and folders represented without a core folder class? | Use `Item`/`ItemGroup` and a core promotion-container capability implemented by folder providers. |
| How do secret fields move between independently keyed controllers? | Use a versioned encrypted secret envelope and reconstruct destination-local `Secret` objects. |
| How does a destination retrieve content without per-user source accounts? | Use an explicitly source-admin-accepted, source-root-scoped controller link. |
| How are multi-item failures handled? | Preflight the full bundle, snapshot changed configs, apply under locks, and compensate on failure. |
| Which public surfaces are in scope? | Stapler browser/API endpoints plus core server-side CLI commands backed by the same service. |
| Which data survives restart and how is it bounded? | Versioned Jenkins persistence for settings/links/requests/history and encrypted staged content subject to configurable size and retention limits. |

## Repository and Primary References

- `core/src/main/java/hudson/model/Item.java`, `ItemGroup.java`, `ItemGroupMixIn.java`, and `AbstractItem.java`: item identity, container model, destination creation, permissions, and in-place XML update.
- `core/src/main/java/hudson/model/Job.java`: job build state and build storage are separate from configuration.
- `core/src/main/java/hudson/util/Secret.java` and `core/src/main/java/jenkins/security/ConfidentialStore.java`: Jenkins-local secret protection.
- `core/src/main/java/hudson/ProxyConfiguration.java`: Jenkins HTTP client construction with configured proxy behavior.
- `core/src/main/java/hudson/cli/CLICommand.java` and existing command extensions in `core/src/main/java/jenkins/cli/`: server-side CLI extension conventions.
- Jenkins [security developer guide](https://www.jenkins.io/doc/developer/security/), [permission model](https://www.jenkins.io/doc/book/security/access-control/permissions/), and [CSRF protection guide](https://www.jenkins.io/doc/book/security/csrf-protection/): permission and state-changing request requirements.
- Jenkins [ItemGroup API](https://javadoc.jenkins.io/hudson/model/ItemGroup.html?is-external=true), [Item API](https://javadoc.jenkins.io/hudson/model/Item.html?is-external=true), and [ItemListener API](https://javadoc.jenkins.io/hudson/model/listeners/ItemListener.html?is-external=true): public extension and lifecycle contracts.
- Java [security standard algorithm names](https://docs.oracle.com/en/java/javase/26/docs/specs/security/standard-names.html): standard JCA algorithm naming. The precise KDF work factor and envelope version require security review during implementation.
