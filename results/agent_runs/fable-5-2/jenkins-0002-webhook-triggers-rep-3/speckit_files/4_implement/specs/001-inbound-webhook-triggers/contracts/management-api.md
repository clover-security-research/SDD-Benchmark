# Contract: Management pages and remote API

Covers FR-001, FR-005, FR-006, FR-009 – FR-015, FR-041, FR-043 – FR-046, FR-048, FR-050 – FR-052, FR-054.

All addresses below require a Jenkins login as usual (subject to the controller's authorization strategy). Every `POST` requires a valid crumb (or API-token authentication, as for any Jenkins POST). When the feature is switched off every address answers `404`.

`<job>` is the job's URL, e.g. `job/folder/job/name`. `<hook>` is the hook ID. `<seq>` is the delivery's sequence number shown in the list.

## Job-level

| Method | Address | Permission | Effect |
|---|---|---|---|
| GET | `<job>/webhooks/` | Item/Read | Hook list: name, preset, URL, owner, enabled, warnings. |
| GET | `<job>/webhooks/api/json` (`api/xml`) | Item/Read | Same data, see *Exported data*. |
| GET | `<job>/webhooks/new` | Item/Configure | Add-webhook form. |
| POST | `<job>/webhooks/create` | Item/Configure + Item/Build on each also-start job | Creates the hook; the answer page shows the secret once (`Cache-Control: no-store`). Refused when the job already has 20. |
| POST | `<job>/webhooks/convert` | Item/Configure; job has a "Trigger builds remotely" token | Creates a Generic hook with a new secret, shown once. Legacy trigger unchanged. |
| GET | `<job>/webhooks/deliveries` | Item/Read | Deliveries tab (all hooks of the job, newest first, paged). |

## Hook-level

| Method | Address | Permission | Effect |
|---|---|---|---|
| GET | `<job>/webhooks/hook/<hook>/` | Item/Read | Hook page: settings (no secret), owner, warnings, change log, example request for Generic hooks. |
| GET | `<job>/webhooks/hook/<hook>/api/json` | Item/Read | Hook data and its deliveries (`?depth=`/`tree=` as usual). |
| GET | `<job>/webhooks/hook/<hook>/configure` | Item/Configure | Edit form. |
| POST | `<job>/webhooks/hook/<hook>/configSubmit` | Item/Configure + Item/Build on each job in the **resulting** also-start list | Saves the edit; owner unchanged; change log names changed fields. |
| POST | `<job>/webhooks/hook/<hook>/enable` | as edit | Enables. |
| POST | `<job>/webhooks/hook/<hook>/disable` | Item/Configure | Disables. |
| POST | `<job>/webhooks/hook/<hook>/doDelete` | Item/Configure | Deletes the hook and its history. |
| POST | `<job>/webhooks/hook/<hook>/regenerateSecret` | as edit | Replaces the secret; the answer page shows it once. Optional `secret` field (GitLab preset only, ≥ 20 characters). |
| POST | `<job>/webhooks/hook/<hook>/takeOwnership` | as edit | Acting user becomes owner. |
| GET | `<job>/webhooks/hook/<hook>/delivery/<seq>/` | Item/Read | Delivery detail: redacted headers, query string, mapped parameters, targets, callback outcome. |
| GET | `<job>/webhooks/hook/<hook>/delivery/<seq>/body` | Item/Read | Stored body as `text/plain; charset=UTF-8` with `X-Content-Type-Options: nosniff` and `Content-Disposition: attachment`. |
| POST | `<job>/webhooks/hook/<hook>/delivery/<seq>/redeliver` | Item/Build on the hook's job | Creates a redelivery; see below. |

A hook requested under a job it does not belong to answers `404`.

### Refusals

| Situation | Answer |
|---|---|
| Missing permission on the job | `403` (or `404` if the user cannot see the job at all, as for any job URL). |
| Acting user lacks Item/Build on an also-start job (create, edit, enable, regenerate, take ownership) | Form error "You need permission to build every job under *also start*" — without naming jobs the user cannot read. |
| 21st hook | Form error with explanation. |
| Invalid field (name, event, pattern, path, URL, callback address outside allowed destinations) | Form error on that field. |
| Redeliver of a rejected attempt, of a delivery older than the last secret regeneration, or whose body is no longer stored | `400` with explanation. |
| Redeliver while backlog is full | `503`. |

### Redeliver semantics

Creates a new delivery `<original id>-r<n>` referencing the original and the acting user, processed under the hook's current configuration from the stored body, headers and query string. Secret and duplicate checks are skipped. A job is started only if both the hook owner and the acting user may build it. On a disabled hook the redelivery is recorded as `disabled`.

## Exported data (`api/json`)

```text
webhooks action
└─ hooks[]            id, name, preset, url, enabled, owner, events[], refPattern,
                      mappings[]{parameter, path}, allowedUrlParameters[],
                      alsoStart[]{name | hidden:true}, callbackUrl,
                      createdBy, createdAt, lastEditedBy, lastEditedAt, secretChangedAt,
                      warnings[], changeLog[]{type, user, at, changedFields[], route}
   └─ deliveries[]    seq, id, receivedAt, sourceAddress, event, outcome, reason, notes[],
                      headers[]{name, value}, queryString, bodySize, bodyUrl,
                      parameters[]{name, value | masked:true, source, truncated},
                      targets[]{job | hidden:true, state, buildNumber, buildUrl, result, reason},
                      callback{url, state, status, latencyMillis, attempts, responseExcerpt, note},
                      originalId, redeliveredBy, redeliverable
   └─ rejected[]      at, sourceAddress, claimedEvent, claimedDeliveryId, reason
```

Rules that hold for HTML, `api/json`, `api/xml` and the CLI alike:

- No field ever carries the secret or its stored form.
- Header values listed in FR-039 appear only as a redaction marker.
- Values of password-type parameters appear only as `masked: true`.
- A job the current user cannot read (or that does not exist) appears as `{"hidden": true}` with no name, URL or build number.
- All strings are data; HTML pages render them escaped.

## Administration

| Method | Address | Permission | Effect |
|---|---|---|---|
| GET | `manage/webhooks/` | Overall/Administer | Settings and statistics page. |
| POST | `manage/webhooks/configSubmit` | Overall/Administer | Saves `enabled`, `workers`, `historySize`, `callbackTimeoutSeconds`, `allowedCallbackDestinations`; applies immediately. |
| GET | `manage/webhooks/api/json` | Overall/Administer | Settings and statistics. |

Statistics (last 60 minutes, per minute): deliveries by outcome (including `rejected`), answer-time percentiles, backlog depth, delivery-to-build-start time, callback successes and failures.

The settings do not appear on the general **System** configuration page and are not readable with Overall/Manage or Overall/SystemRead.

## Job configuration (`config.xml`)

Hooks appear in a job's `config.xml` as:

```xml
<properties>
  <jenkins.webhooks.WebhookJobProperty>
    <hooks>
      <jenkins.webhooks.Webhook>
        <id>…</id> <name>…</name> <preset>GITHUB</preset>
        <secret>webhook-v1:…</secret>
        <events><string>push</string></events>
        <refPattern>refs/heads/main</refPattern>
        <mappings>…</mappings> <allowedUrlParameters/> <alsoStart/>
        <callbackUrl>…</callbackUrl> <enabled>true</enabled>
        <owner>…</owner> <createdBy>…</createdBy> <createdAt>…</createdAt>
        <lastEditedBy>…</lastEditedBy> <lastEditedAt>…</lastEditedAt>
      </jenkins.webhooks.Webhook>
    </hooks>
  </jenkins.webhooks.WebhookJobProperty>
</properties>
```

Rules for configuration submitted by any route (`config.xml` POST, `createItem`, copy, CLI `create-job`/`update-job`/`copy-job`, configuration-as-code tooling):

- `<secret>` is opaque, bound to its hook ID and controller. Extended Read exports blank it.
- `<owner>`, `<createdBy>`, `<createdAt>`, `<lastEditedBy>`, `<lastEditedAt>` are outputs. Submitted values are ignored, except that an `<owner>` different from the stored one is a request by the **submitter** to take ownership.
- An unchanged hook re-submitted to the same job on the same controller keeps its ID, secret and owner.
- A changed hook is an edit by the submitter and is subject to the same permission rule as the edit form; a refused edit leaves the stored hook as it was.
- A hook with a new ID, an ID in use on another job, or a secret not valid for its ID is a new hook owned by the submitter, with a new ID where needed and a newly generated secret (obtain it with **Regenerate secret**). If the submitter may not build one of its also-start jobs it is stored disabled.
- A hook missing from the submitted configuration is deleted.
- Refusals are listed on the job's Webhooks page; the configuration request itself still succeeds.
