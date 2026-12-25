# Contract: New public API for plugins

New API in Jenkins core, all marked `@since TODO`. Everything else in `jenkins.share` is `@Restricted(NoExternalUse.class)`.

## Permission

`hudson.model.Run.SHARE` ("Run/Share"), scope `RUN`. Implied by `Item.READ` unless the controller is started with `-Dhudson.model.Run.SHARE_IMPLIED_BY_READ=false`.

## Cause

`jenkins.share.SharedLinkCause extends hudson.model.Cause`: `getLabel()`, `getSharerId()`, `getShortDescription()`. Recorded on builds started through Run again.

## Extension points

| Type | Purpose | Methods |
|---|---|---|
| `jenkins.share.SharedLinkListener` | Audit plugins (FR-047) | `onCreated(SharedLinkEvent)`, `onExtended(SharedLinkEvent)`, `onRevoked(SharedLinkEvent)`, `onDelivered(SharedLinkEvent, DeliveryOutcome)`; all default no-op |
| `jenkins.share.SharingRestriction` | Lets item types (for example folders) disallow sharing | `boolean isSharingDisallowed(Item item)`; consulted for a job and each ancestor item |
| `jenkins.share.SharedTestResultsProvider` | Supplies test results to the Tests section | `boolean hasResults(Run<?,?>)`, `SharedTestSummary getSummary(Run<?,?>)`, `List<SharedTestCase> getCases(Run<?,?>)`, `SharedTestCase getCase(Run<?,?>, String id)`; data classes are immutable values |
| `jenkins.share.ShareLinkMailSender` | Sends link emails | `boolean isConfigured()`, `void send(List<String> recipients, String subject, String plainTextBody) throws IOException` |

`SharedLinkEvent` exposes: job full name, build number, sharer id, acting user id, sections, link `ref`, expiry. It never exposes the link id, the link URL, webhook URLs or email addresses. `DeliveryOutcome` exposes type (email or chat), success, and attempt number.

## System properties

| Property | Default | Effect |
|---|---|---|
| `jenkins.share.SharedBuildLinks.PREVIEW` | `false` | Must be `true` for the feature to be available during the preview period |
| `hudson.model.Run.SHARE_IMPLIED_BY_READ` | `true` | `false` makes Run/Share an explicitly granted permission |
