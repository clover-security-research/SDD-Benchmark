# Contract: Item reference

The stable identifier that links Nextcloud, load files and review platforms (FR-027).

## Grammar

```text
item-ref  = source ":" user-id ":" item-id
source    = %x61-7A *( %x61-7A / DIGIT / "_" )        ; lowercase provider id, e.g. files, calendar, contacts
user-id   = 1*64( ALPHA / DIGIT / SP / "_" / "." / "@" / "-" / "'" )   ; Nextcloud user-ID character class, never ":"
item-id   = 1*400( VCHAR / SP )                          ; provider-native id, MAY contain ":"
```

- Parsing is `explode(':', $ref, 3)`. The first two `:` are separators, and everything after them belongs to the item ID. This is required because calendar item IDs are `<calendarUri>:<uid>`.
- Leading and trailing whitespace is trimmed before parsing. Internal whitespace is significant.
- Maximum total length is 512 bytes. Longer input is `malformed`.
- Examples: `files:jdoe:48211`, `calendar:jdoe:personal:3f1c…@example.com`, `contacts:jdoe:contacts:abcd-1234.vcf`.
- In URLs the whole reference is percent-encoded as one path segment, including `:`, `/` and `@`.

## Resolution rules (`ItemAccessGuard`)

Given `(caseId, ref)` and the current user, the steps run in this order. Any failure stops processing before later steps run:

1. **Case role**: the caller must be owner, member or instance admin of `caseId`. Otherwise the response is "Case not found" (404).
2. **Parse**: on failure the result is `malformed` (400 in single-item APIs; listed as rejected in exports).
3. **Source**: it must be a currently registered provider. Otherwise `source_missing`: 404 for single-item APIs, rejected in exports.
4. **Custodian rule**: `user-id` must have a row in `lh_custodians` for `caseId` *now*. Otherwise the caller gets 404 "Item not found", the case log gets `item.access_refused` with the raw reference, and nothing about the item is read. Admins acting through the case are subject to the same rule (FR-029).
5. **Lookup**: `provider->get(user-id, item-id)` returns the item as seen by the custodian. This includes items shared *with* the custodian, and excludes items the custodian cannot see, so an item ID belonging to another account resolves to nothing.
6. **Preserved fallback** (`files` only): when step 5 returns null, the guard looks up the latest `lh_preserved` row with `user_id = user-id AND file_id = item-id`, giving `state = preserved`.
7. Otherwise the result is `state = unavailable` (viewer), or rejected `unavailable` (export), and the case log gets `item.unavailable`.

Resolution never consults result sets. A reference from a deleted result set, a load file or a review platform resolves identically, within these rules.

## Guarantees

- No code path other than `ItemAccessGuard` calls `IAccountScopedSearchProvider::get()` or `readContent()` from within the app. A unit test scans `apps/legal_hold/lib` to enforce this.
- The same reference always identifies the same item for as long as the provider's ID is stable. For files, the ID is the file-cache file ID, which is stable across renames and moves within the account.
