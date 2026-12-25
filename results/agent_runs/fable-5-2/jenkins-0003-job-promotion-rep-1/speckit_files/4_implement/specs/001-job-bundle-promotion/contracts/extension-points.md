# Contract: Extension Points for Plugins

Only these three types are public API of the feature (`@since TODO`). Everything else in `jenkins.bundle` is `@Restricted(NoExternalUse.class)`.

## `jenkins.bundle.imports.PreviewWarningProvider`

Contributes per-item warnings to an import preview (FR-016).

| Input | Notes |
|---|---|
| parsed configuration (DOM, read-only) | the bundle's XML after safe parsing; **never** an unmarshalled object; secrets already replaced by a mask |
| relative path and resolved item type | |
| destination `ItemGroup` | the item's immediate parent on the target, or the nearest existing ancestor |
| `Authentication` of the importing user | |

Output: zero or more warnings `{kind, text}`; `text` is plain text.

Rules for implementers:

- Report only what the given user could already learn when configuring an item in that destination. Evaluate lookups as that user, not as the system.
- Do not instantiate, load or execute anything from the configuration.
- Must be fast and must not perform network calls.

Implementations in core: installed-plugin check (missing / older, without revealing the installed version), agent-label check. Expected from the Credentials plugin: credential identifiers not available to the destination for that user. Until such a provider is installed, the preview states that credential references were not checked.

## `jenkins.bundle.BundleListener`

Receives audit events (FR-062). All methods have empty default bodies.

| Event | Data |
|---|---|
| `onExported` | user, root item full name, item count, whether secrets were included, transport (file or link + target fingerprint) |
| `onImported` | user, approver (if any), destination, origin, per-item result, request id (if any) |
| `onImportFailed` | user, destination, origin, failing item, message |
| `onLinkChanged` | user, side (source/target), kind (added, confirmed, removed, accepted, scope changed, revoked, identity changed), folder, peer fingerprint |
| `onProtectionChanged` | user, folder, new value |
| `onRequestStateChanged` | request id, old state, new state, acting user |

Events never contain configuration content, secret values, passphrases, nonces or signatures. Listener exceptions are logged and do not affect the operation.

## Interaction with existing extension points (no change to their contracts)

- `jenkins.security.ExtendedReadRedaction`: applied to the exported configuration of every item the exporter may not configure, in addition to secret omission.
- `hudson.model.listeners.ItemListener` / `SaveableListener`: fired by the existing create and update code paths the applier calls; after a rollback, listeners see a further update or delete for the affected items.
- `hudson.security.csrf.CrumbExclusion`: one new implementation, matching exactly `/controller-link/browse` and `/controller-link/pull`.
