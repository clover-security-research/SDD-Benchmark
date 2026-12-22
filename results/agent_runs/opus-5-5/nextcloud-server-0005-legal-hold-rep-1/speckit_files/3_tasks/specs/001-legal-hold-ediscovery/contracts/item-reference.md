# Contract: Item reference

## Format

```text
<source>:<custodian uid>:<item id>
```

- `source`: the id of a registered `NCU\Search\IAccountScopedSearchProvider` (`files`, `calendar`, `contacts`), matching `^[a-z0-9_]{1,32}$`.
- `custodian uid`: a Nextcloud user id. User ids cannot contain `:`, so the second `:` always ends the uid. It must match the server's allowed user id characters and be 1–64 chars long.
- `item id`: everything after the second `:`, as returned by `AccountScopedSearchResult::getId()`. It may contain `:`. 1–400 bytes, no control characters.

Examples: `files:jdoe:48211`, `calendar:jdoe:personal/abc-123.ics`, `contacts:jdoe:contacts/9f1e.vcf`.

Parsing trims surrounding whitespace (pasted lists), and rejects empty lines silently and anything else that does not match with `invalid_format`.

## Resolution rules (`ItemAccessGuard::resolve`)

Steps run in this order, and processing stops at the first failure:

1. The requester is on the case team or an admin. Otherwise the case is "not found".
2. The case is `open`. Otherwise `case_closed`.
3. `source` is in the case's `sources` and `IAccountScopedSearchProviderRegistry::getProvider(source)` is non-null. Otherwise `source_unavailable`.
4. `uid` has a custodian row on **this** case with `released_at IS NULL`. Otherwise `not_available`.
5. The provider `get(uid, itemId)` returns an item. For `files`, the node's owner must also be `uid`. If the item is missing and the source is `files`, the latest preserved copy `(uid, file_id = itemId, preserved_at ≥ held_at)` is used instead. Otherwise `not_available`.

The reasons in steps 4 and 5 are identical and are logged identically, so a requester cannot tell "not a custodian", "item never existed" and "item belongs to someone else" apart.

## Uses

The reference is shown in the viewer, stored in result rows and tags, written to `loadfile.csv`, accepted in the pasted export list, and passed to review platforms as the document identifier.
