# OCS API Contract: Legal Hold and eDiscovery

This is a planning-level contract for the bundled app's authenticated OCS API. Routes use the normal Nextcloud OCS base path:

```text
/ocs/v2.php/apps/legal_hold/api/v1
```

Requests use the standard Nextcloud OCS headers and response envelope. Mutations require the normal session CSRF token when cookie-authenticated. Pagination uses the repository's standard limit/offset conventions unless a route returns a persisted asynchronous job. The UI is a client of this same contract.

## Authorization and error behavior

- Case routes require membership in that case or instance administrator access. Owner-only operations additionally require the case owner or instance administrator.
- Check access in the service before loading or changing case-scoped content. Unauthorized and unknown case/item IDs return a uniform not-found response with no identifying data.
- A closed case allows reads to authorized members but rejects case-work mutations, except permitted administrative operations.
- A background worker revalidates case state and ACL before performing case work or exposing results.
- Destination credentials, item content, and preserved content are never returned in JSON metadata. Content and export downloads are streamed only after authorization.
- OCS errors use the standard envelope with a safe machine-readable error code and translated message. Failed submissions return field or per-reference errors without echoing secrets or full remote response bodies.

## Resource routes

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/cases` | List cases visible to the caller. Administrators may request the instance-wide list. |
| `POST` | `/cases` | Create a case; caller becomes owner and a case log entry is written. |
| `GET` | `/cases/{caseId}` | Return authorized case metadata and summary. |
| `PATCH` | `/cases/{caseId}` | Update case name, matter number, description, or default hold type while open. |
| `POST` | `/cases/{caseId}/close` | Close the case, release its custodian holds, and make it read-only. |
| `POST` | `/cases/{caseId}/transfer-owner` | Transfer ownership to an eligible eDiscovery manager. |
| `GET`, `POST` | `/cases/{caseId}/members` | List/add members, including guest accounts. |
| `DELETE` | `/cases/{caseId}/members/{userId}` | Remove a member; owner-only. |
| `GET`, `POST` | `/cases/{caseId}/custodians` | List/add custodians. Add accepts account lookup input and hold type. |
| `PATCH` | `/cases/{caseId}/custodians/{custodianId}` | Change notified/silent mode for an active hold. |
| `DELETE` | `/cases/{caseId}/custodians/{custodianId}` | Release this case's hold on the custodian. |
| `GET` | `/cases/{caseId}/log` | Read paginated case activity entries. |
| `GET` | `/search-providers` | List installed account-scoped providers and their searchable properties. |
| `POST` | `/cases/{caseId}/searches` | Create a saved search and enqueue its execution. |
| `GET` | `/cases/{caseId}/searches` | List searches and states. |
| `GET` | `/cases/{caseId}/searches/{searchId}` | Read definition, aggregate state, and per-custodian/provider completion. |
| `POST` | `/cases/{caseId}/searches/{searchId}/rerun` | Queue another run from the saved definition. |
| `DELETE` | `/cases/{caseId}/searches/{searchId}` | Mark a result set deleted and log the action. |
| `GET` | `/cases/{caseId}/searches/{searchId}/results` | List result rows with filters and pagination. |
| `GET` | `/cases/{caseId}/items/resolve?reference={itemReference}` | Return current item metadata/context or held-item metadata. |
| `GET` | `/cases/{caseId}/items/content?reference={itemReference}` | Stream the authorized native item content. |
| `PUT`, `DELETE` | `/cases/{caseId}/items/tags` | Add/remove a standard or case-specific tag for an item reference. |
| `POST` | `/cases/{caseId}/exports` | Queue an export from a search/tag filter or list of up to 50,000 references. |
| `GET` | `/cases/{caseId}/exports` | List exports and their retention state. |
| `GET` | `/cases/{caseId}/exports/{exportId}` | Read aggregate state and item-level included/invalid/unavailable outcomes. |
| `GET` | `/cases/{caseId}/exports/{exportId}/download` | Stream a completed export and record the download. |
| `GET`, `POST` | `/cases/{caseId}/destinations` | List/create WebDAV, S3-compatible, or Relativity destinations. |
| `PATCH`, `DELETE` | `/cases/{caseId}/destinations/{destinationId}` | Update/disable a destination. Secret values are write-only. |
| `POST` | `/cases/{caseId}/destinations/{destinationId}/test` | Queue or perform a bounded connection check; return status and at most 4 KB response text. |
| `POST` | `/cases/{caseId}/exports/{exportId}/deliveries` | Queue delivery to an authorized destination. |
| `GET` | `/cases/{caseId}/deliveries/{deliveryId}` | Read status, attempts, safe last response excerpt, and retry timing. |

Instance administration routes require instance administrator authorization:

| Method | Route | Purpose |
|---|---|---|
| `GET`, `PUT` | `/admin/settings` | Read/update default hold type, notice template, reminder intervals, export retention, metrics opt-in, and delegated manager groups. |
| `GET` | `/admin/overview/cases` | List cases for operational review. |
| `GET` | `/admin/overview/cases/{caseId}/custodians` | List custodians for a case. |
| `GET` | `/admin/overview/held-accounts` | List accounts with at least one active hold. |
| `GET` | `/admin/overview/usage` | Review preservation usage by account. |

## Payload shapes

The following JSON objects describe app payload fields inside the OCS data value; standard OCS envelope fields are omitted.

### Case create/update

```json
{
  "name": "Matter name",
  "matterNumber": "M-2026-42",
  "description": "Matter context",
  "defaultHoldType": "notified"
}
```

Case reads include `id`, the submitted fields, `ownerUid`, `status`, `createdAt`, `closedAt`, and aggregate member/custodian/search/export counts. Admin-only fields are omitted for non-admin callers.

### Search submission

```json
{
  "name": "Initial collection",
  "custodianIds": ["uid-1", "uid-2"],
  "sources": [
    {
      "providerId": "files",
      "filter": {"operator": "and", "arguments": []},
      "properties": ["name", "mtime", "size"]
    }
  ]
}
```

Provider filters and selectable properties are validated against `/search-providers`. An empty custodian list means all active case custodians. Status reads expose per-custodian/provider outcomes and safe incompleteness reasons.

### Item reference

The canonical logical form is `provider:custodianUid:itemId`. Each component is RFC 3986 percent-encoded before joining with literal colons. The app stores the three components separately, parses strictly, and returns malformed, unknown, or unavailable references as individual errors.

### Export submission

```json
{
  "searchId": 12,
  "references": [],
  "tagIds": [3, 4]
}
```

Provide either `searchId` with optional `tagIds`, or `references`; reject mixed incompatible source selectors. Every submitted reference receives an outcome. The CSV load file includes reference, custodian, source, path, original name, size, SHA-256, created/modified dates, and review tags. The package also contains native files by custodian/path and `case-log.csv`.

### Destination submission

```json
{
  "name": "Review platform",
  "type": "webdav",
  "endpoint": "https://review.example.invalid/import",
  "credentials": {"username": "service-user", "password": "write-only"},
  "privateEndpointAuthorizationId": null
}
```

The secret field is write-only. Response objects include only destination identity, type, endpoint display value, and a credential-present flag. Private endpoints require an administrator-issued authorization reference. Destination type adapters validate the fields they accept.

## Asynchronous behavior

- Search, export, and delivery creation return a persisted resource ID with its initial `queued` state. Clients poll the corresponding GET route.
- Search reports `completed_with_incomplete_sources` when any provider run is unavailable or truncated while other results remain usable.
- Export reports each input as included, invalid, unavailable, or failed; a partial export is never reported as a fully complete export.
- Delivery reports attempt count and next retry time. Retry stops after 24 hours or a terminal success; the latest safe response excerpt is bounded to 4 KB.
- Closing a case rejects new work. Queued work receives a final visible state and case log entry after the worker rechecks that the case is closed.
