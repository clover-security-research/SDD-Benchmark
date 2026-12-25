# Item Reference, Export Package and Integration Contracts

## Item reference (FR-026)

`<provider>:<custodian user ID>:<item ID>`, e.g. `files:jdoe:48211`. Provider ids are lowercase `[a-z0-9_]+` as returned by `IAccountScopedSearchProvider::getId()`. Item ID contains no `:` (providers percent-encode if needed). The custodian segment may contain `:`; it is resolved against the case's current custodians (see research D9). Anything else returns "not a valid item reference". Deep link: `/apps/legal_hold/cases/{caseId}/items/{itemRef}` (URL-encoded).

## Export ZIP (FR-032)

```text
<custodian>/<path-as-in-account>/<file>     # natives; preserved copies use the path at preservation time
loadfile.csv
caselog.csv
```

`loadfile.csv` columns, in order, UTF-8 with header, RFC 4180 quoting; cells starting with `=`, `+`, `-`, `@` are prefixed with `'`:

`item_reference, custodian, provider, path, original_name, size, sha256, created, modified, review_tags`

Dates ISO 8601 UTC; `review_tags` semicolon-separated. `sha256` is computed over the exact bytes written into the ZIP. `caselog.csv` columns: `time, actor, action, subject`. Unresolved references are not in the ZIP; they are listed on the export record and in the UI.

## Core event (new, experimental)

`NCU\Files\Events\BeforeUserDataExpiryEvent(string $userId, string $kind)` where `kind` is `trash` or `versions`; listeners call `veto()`; dispatchers must skip the user and remove nothing when `isVetoed()`.

## Retention integration

Files of held accounts carry the `Legal hold` system tag (notified) or the invisible hold tag (silent, not for admin custodians). Retention apps should skip files bearing either tag id; ids are available from `OCA\LegalHold\Service\HoldService::getMarkerTagIds()`.

## Events consumed by `admin_audit`

`CriticalActionPerformedEvent` messages for: case opened/closed/deleted/handed over, custodian added/removed, hold placed/released, export created, delivery, app disabled with active holds.

## Notification object

Type `legal_hold_notice`, object id = custodian row id; actions: *Acknowledge* (POST to `/notices/{id}/acknowledge`).
