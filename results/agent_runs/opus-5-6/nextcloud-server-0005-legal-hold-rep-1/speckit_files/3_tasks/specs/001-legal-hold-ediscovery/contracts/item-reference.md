# Contract: Item References

```text
<provider>:<custodian user ID>:<item ID>
```

| Example | Item |
|---|---|
| `files:jdoe:48211` | File ID 48211 as seen by `jdoe` |
| `calendar:jdoe:personal:6F1B-22@example.com` | Object in calendar `personal` |
| `contacts:jdoe:contacts:a1b2.vcf` | Card in address book `contacts` |

## Parsing

1. Remove surrounding white space.
2. Split at the first two colons only. The rest, including further colons, slashes and percent signs, is the item ID and is passed to the provider unchanged.
3. The provider must match `[a-z][a-z0-9_]*`. In the user ID, `%25` and `%3A` stand for `%` and `:`.
4. Anything else, or more than 2,048 bytes, is malformed.

Links encode the whole reference with `encodeURIComponent`. If an item is not found, one further attempt covers references pasted into an address without encoding (calendar and address book names containing encoded characters).

## Resolving

A reference grants nothing. `ItemResolver` is the only code that turns one into content, for viewing, downloads, tags, exports and jobs. Each time it checks, in this order and from the primary database:

1. The user has the `content` permission on the case, which must be open.
2. The user ID equals that of a custodian of this case whose hold is `active`, compared byte for byte.
3. The provider returns the item for that account.
4. For `files` only, if step 3 finds nothing: preserved copies with this file ID linked to this case's current hold.

If step 2 or all later steps fail, the answer is the same `404 not_found`, and the case log records the attempt.

An item missing because of a read error is reported as unavailable, not as missing. This applies only after step 2 has succeeded.

After success, the provider's own ID gives the **canonical reference**, used for tags, logs, results and exports.

## Preservation marker

An item is *preserved by this hold* only if it is a file in the custodian's own home storage. Everything else, including calendars and contacts, is marked *not preserved by this hold*.
