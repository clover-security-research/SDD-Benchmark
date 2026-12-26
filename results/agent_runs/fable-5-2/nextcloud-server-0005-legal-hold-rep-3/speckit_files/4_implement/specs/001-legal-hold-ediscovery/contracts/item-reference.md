# Contract: Item reference

**Feature**: `001-legal-hold-ediscovery` (FR-042 to FR-046, FR-052)

An item reference is the stable name of an item. It appears in the viewer, in result sets, in `loadfile.csv` and in review platforms, and comes back from all of them.

## Format

```text
<provider>:<custodian user ID>:<item ID>
```

| Part | Rule |
|---|---|
| provider | ID of a registered account-scoped search provider: `files`, `calendar`, `contacts`. Lower case, `[a-z][a-z0-9_]{0,31}`. |
| custodian user ID | A Nextcloud user ID, 1 to 64 characters from `A-Z a-z 0-9 _ . @ ' -` and space. Never contains a colon. |
| item ID | The provider's own ID, percent-encoded so that it contains no colon: `rawurlencode()` of the native ID. 1 to 512 characters from `A-Z a-z 0-9 . _ ~ - %`. |

A reference has exactly two colons. Examples:

```text
files:jdoe:48211
calendar:jdoe:personal%3A6f1c2a9e-0b7d-4a55-9f0e-2d5b1c7a8e10
contacts:jdoe:contacts%3A3d9a7c1e-55aa-4b0f-8a7e-0c1d2e3f4a5b.vcf
```

In a URL the whole reference is one path segment and is percent-encoded once more by the client.

## Resolution

A reference is resolved inside one case, for one requester, and only if **all** of these hold, checked in this order:

1. The reference matches the format.
2. The requester is owner or member of the case. Instance administrators outside the team are refused.
3. The case is open.
4. The account named in the reference is a custodian of **this** case now (`released_at IS NULL`).
5. The provider is registered on the instance.
6. The item is visible to that account (`IAccountScopedSearchProvider::get()` is not null), or, for `files`, the file ID belongs to a file in that account's own home storage that is in the trash or is a preserved copy.

If any step fails, the answer is the same "not found" as for a reference that never existed, and the attempt is written to the case log (`item_refused`, with the reference as given, truncated to 700 characters). Steps 1 to 4 are decided without calling a provider.

Resolution never consults a result set. A reference from a deleted result set, an old load file or a review platform resolves as long as the six conditions hold.

The same resolution is used for viewing, preview, download, tagging, creating an export and building it in the background. For a background build, "the requester" is the user who created the export, with their role at build time.

## Stability

- `files`: the item ID is the file ID. It survives renames, moves, deletion into the trash and preservation, because all of these stay inside the account's home storage. It does not survive a move to another storage; the preserved copy made at that moment is then found through the same ID.
- `calendar`, `contacts`: the item ID is the provider's native ID (collection URI and object UID or URI). It survives edits; it does not survive a move to another calendar or address book.

## State reported with a resolved item

| Field | Meaning |
|---|---|
| `deleted` | The item is no longer among the account's live data and was opened from the trash or a preserved copy. |
| `preserved` | The item lies in the account's own home storage and is covered by preservation. False for received shares, group folders, external storage, calendars and contacts. |
| `versions` | For files: live versions and preserved earlier contents, each with time, size and, once computed, SHA-256. |
