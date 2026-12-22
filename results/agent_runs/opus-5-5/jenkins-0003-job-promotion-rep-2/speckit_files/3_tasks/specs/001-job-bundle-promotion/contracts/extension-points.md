# Contract: Extension points and metrics

Covers FR-006, FR-034, FR-038. These are the only new public (`@since TODO`) Java APIs; everything else in
`jenkins.promotion` is `@Restricted(NoExternalUse.class)`.

## `jenkins.promotion.PromotionListener` (abstract class, `ExtensionPoint`)

All methods have empty default implementations; exceptions thrown by listeners are logged and ignored (never break an
import). Called after the fact, on the thread that performed the action, with `Jenkins.getAuthentication2()` of the actor.

| Method | When | Event payload (immutable; never contains secret values or passphrases) |
|--------|------|----------------------------------------------------------------------|
| `onExported(ExportEvent)` | bundle produced (export, pull, handoff) | item full names, user or target fingerprint, omitted-secret count, content fingerprint |
| `onSourceRequest(SourceRequestEvent)` | source received a signed call (accepted or refused) | type, trusted controller name/fingerprint, scope rule, items, result code |
| `onStaged(StagedEvent)` | staged import created | destination, origin, owner, content fingerprint |
| `onApplied(AppliedEvent)` | atomic apply finished | destination, actor, requester (opt), per-item action, success/failure, rolled back |
| `onRequestChanged(RequestEvent)` | request created / approved / reopened / applied / failed / expired / withdrawn | request id, protected folder, from/to state, actor |

## `jenkins.promotion.CredentialIdResolver` (abstract class, `ExtensionPoint`)

```text
enum Result { FOUND, MISSING, UNKNOWN }
Result resolve(String credentialsId, ItemGroup<?> context)   // run as the importing user
```

Used by the preview to produce `MISSING_CREDENTIAL` warnings. With no implementation installed, IDs are reported as
`CREDENTIAL_UNVERIFIABLE`. The Credentials plugin is expected to contribute the implementation.

## Metrics (`/manage/promotion/api/json`, Overall/Administer)

```json
{
  "exports": 0, "pulls": 0,
  "importsCreated": 0, "importsUpdated": 0, "importsFailed": 0,
  "requestsOpened": 0, "requestsApproved": 0, "requestsExpired": 0,
  "previewToApplyMillis": {"count": 0, "sum": 0, "max": 0, "p50": 0}
}
```

Counters reset on restart. Diagnostic loggers: `jenkins.promotion.bundle`, `jenkins.promotion.link`,
`jenkins.promotion.importing` (FINE), never logging secret values, passphrases or item configuration content.
