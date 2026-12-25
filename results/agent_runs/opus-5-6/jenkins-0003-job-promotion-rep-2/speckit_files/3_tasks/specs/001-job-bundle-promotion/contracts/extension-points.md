# Contract: public Java API

Everything else in `jenkins.promotion` is restricted. New public types carry `@since TODO`.

| Type | Kind | Purpose |
|---|---|---|
| `PromotionListener` | `ExtensionPoint` | `onImportCompleted(CompletedImport)`, called after commit (FR-052) |
| `CompletedImport` | Immutable value | Importer, requester, approver, time, origin, affected item full names and actions |
| `SecretCodec` | `ExtensionPoint` | Transport for a secret encoding |
| `ConfigInspector` | `ExtensionPoint` | Classifies config content and reports missing references |

## Rules

- **PromotionListener**: exceptions are logged and do not affect the import. `CompletedImport` has no secret, config or diff.
- **SecretCodec**: `getId()` is stable and stored in bundles. `decode(String)` returns plaintext bytes, or null if the text is not its encoding; `encode(byte[])` returns the text for this controller. Plugins supplying one must also supply an `ExtendedReadRedaction`, as only redacted values are offered to codecs.
- **ConfigInspector**: receives a parsed config with secrets replaced and the item or destination group. Returns *access* elements, *credential* elements with the required permissions, and warnings. It must not load items or contact other systems. If one throws, credential changes in that config are treated as not permitted.
