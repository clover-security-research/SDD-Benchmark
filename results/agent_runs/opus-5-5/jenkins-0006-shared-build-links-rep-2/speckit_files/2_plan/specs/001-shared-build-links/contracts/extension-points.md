# Contract: Java extension points, delivery payloads and logging

## `jenkins.share.SharedLinkListener` (audit, FR-050)

```java
public abstract class SharedLinkListener implements ExtensionPoint {
    public void onCreated(SharedLinkEvent e) {}
    public void onExtended(SharedLinkEvent e) {}
    public void onSharedAgain(SharedLinkEvent e, String newRef) {}
    public void onRevoked(SharedLinkEvent e) {}
    public void onRerun(SharedLinkEvent e, long queueId) {}
    public void onDelivered(SharedLinkEvent e, DeliveryType type) {}
    public void onDeliveryFailed(SharedLinkEvent e, DeliveryType type, String error) {}
}
```

`SharedLinkEvent` is immutable and has `getRef()`, `getJobFullName()`, `getBuildNumber()`,
`getActor()` (user id or `SYSTEM`), `getSections()`, `getExpiresAt()` and `getLabel()`. It **never**
exposes the link id or a webhook URL. Listeners are called through `jenkins.util.Listeners.notify`,
so an exception in one listener is logged and does not affect the others or the request.

## `jenkins.share.delivery.SharedLinkMailSender` (FR-038)

```java
public abstract class SharedLinkMailSender implements ExtensionPoint {
    /** Whether mail can be sent now (e.g. SMTP configured). Email option is hidden otherwise. */
    public abstract boolean isConfigured();
    /** Sends one message; throws on failure so the delivery can be retried. */
    public abstract void send(List<String> recipients, SharedLinkMessage message) throws IOException;
}
```

`SharedLinkMessage` has `getSubject()`, `getPlainText()`, `getHtml()` (pre-escaped), `getUrl()`,
`getLabel()`, `getBuildDisplayName()` and `getResult()`. Core uses the first registered
implementation whose `isConfigured()` is true. Core ships none (research R16).

## Chat payloads (FR-038, FR-040)

Each message contains the label, `<job display name> <build display name>`, the result (or
"running") and the link URL. All text is JSON-encoded. Markdown and HTML special characters in user
text are escaped for each service.

| Service | Host match | Body |
|---|---|---|
| Slack | `hooks.slack.com` | `{"text": "...", "blocks":[section mrkdwn + button(url)]}` |
| Microsoft Teams | `*.webhook.office.com`, `*.logic.azure.com`, `*.environment.api.powerplatform.com` | `{"type":"message","attachments":[{"contentType":"application/vnd.microsoft.card.adaptive","content":{AdaptiveCard 1.4 with TextBlocks + Action.OpenUrl}}]}` |
| Google Chat | `chat.googleapis.com` | `{"text":"...","cardsV2":[{cardId, card:{header, sections:[widgets: textParagraph, buttonList(openLink)]}}]}` |
| Mattermost | admin allowlist only (service chosen in the dialog) | Slack-compatible `{"text":"...", "attachments":[…]}` |

**Send test** sends the same layout with label "Jenkins test message" and the build's real details.

Request: `POST`, `Content-Type: application/json; charset=UTF-8`, connect and request timeout 30 s,
configured proxy, no automatic redirects. Manual redirects are followed for at most 3 hops, and each
target is re-validated.

## Logging (`jenkins.share`)

| Level | Message pattern |
|---|---|
| INFO | `Shared link {ref} created by {actor} for {job} #{n} sections={…} expires={iso}` |
| INFO | `Shared link {ref} extended by {actor} to {iso}` / `shared again as {newRef}` / `revoked by {actor}` |
| INFO | `Shared link {ref} queued re-run of {job} (queue item {id})` |
| INFO | `Shared link {ref} delivered via {type} to {host or n recipients}` / `delivery via {type} failed: {error}` |
| FINE | `Shared link {ref} viewed ({path class})` / `download {NEW|RESUME|EXHAUSTED} {artifact path}` |

Link ids and webhook URLs never appear in any log message, exception message or audit event.

## Telemetry (`jenkins.share.SharedBuildLinksTelemetry`, FR-052)

Content (aggregate only): `{"linksCreatedLastWeek":N, "sections":{"CONSOLE":n,…},
"delivery":{"NONE":n,"EMAIL":n,"SLACK":n,"TEAMS":n,"MATTERMOST":n,"GOOGLE_CHAT":n},
"openedAtLeastOnceRatio":0.0–1.0, "enabled":true}`. It contains no names, refs, ids, hosts or
counts per job.
