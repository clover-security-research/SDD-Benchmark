# Contract: Extension Points and Java API

New public types carry `@since TODO`. Everything else in `jenkins.share` is `@Restricted(NoExternalUse.class)`.

| Type | Purpose |
|---|---|
| `Run.SHARE` | Permission `hudson.model.Run.Share`, scope `RUN`. Plugins must not rely on it alone; see [R7](../research.md#r7-runshare-permission) |
| `SharedLinkListener` | Audit events: `onCreated`, `onExtended`, `onRevoked`, `onDelivery`, `onRerun` |
| `SharedTestResultProvider` | `@CheckForNull SharedTestResults get(Run<?, ?> run)`. The first non-null result is used, before the built-in one |
| `ShareLinkMailSender` | `boolean isAvailable()` and `void send(recipient, subject, body)`. Lets the Mailer plugin replace the built-in bridge |

**`SharedLinkEvent`** is immutable: reference, job full name, build number, sections, sharer id, and either the acting user id or, for reruns, the requester's network address. Delivery events add type and outcome. It never contains the id, address, webhook or recipients. Exceptions from listeners are logged and don't affect the operation. Listeners are called after the change is saved.

**Logging**: Logger `jenkins.share.SharedLinkAudit`. The events above are logged at INFO with the same fields; views and downloads at FINE.

**Usage statistics**: Links created per week, counts per section, counts per delivery type, and share of links opened at least once.
