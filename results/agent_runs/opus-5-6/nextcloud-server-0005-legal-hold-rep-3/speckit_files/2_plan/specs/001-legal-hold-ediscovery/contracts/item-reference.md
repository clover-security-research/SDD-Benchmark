# Contract: Item references

```text
<provider>:<user ID>:<item ID>        files:jdoe:48211
```

## Format

| Part | Characters left as they are | Everything else |
|---|---|---|
| provider | `a-z 0-9 _ -` | Not allowed |
| user ID | `A-Z a-z 0-9 . _ - @` | Percent-encoded per UTF-8 byte, upper-case hex |
| item ID | `A-Z a-z 0-9 . _ - @ :` | Percent-encoded per UTF-8 byte, upper-case hex |

- `%` is always encoded. This includes a `%` that is already part of a provider's ID.
- Split at the first two colons. Later colons belong to the item ID.
- Maximum length: 4,000 bytes.
- The provider is the ID used by the source: `files`, `calendar` or `contacts`.

| Raw values | Reference |
|---|---|
| `files`, `jdoe`, `48211` | `files:jdoe:48211` |
| `files`, `Jane Doe`, `7` | `files:Jane%20Doe:7` |
| `files`, `a:b`, `7` | `files:a%3Ab:7` |
| `calendar`, `jdoe`, `work%20trips:ev/1⏎x` | `calendar:jdoe:work%2520trips:ev%2F1%0Ax` |

## Parsing

1. Remove surrounding white space.
2. Split, decode and check that every part is present and valid UTF-8.
3. Encode again. The result is the canonical form, used for storage, comparison and output. Input in another valid spelling, for example with lower-case hex, is accepted.

Changing this format breaks references already stored in review platforms, so tests pin the table above.

## Resolving

`ItemResolver::resolve(case, user, reference)` is the only way from a reference to an item. Checks in this order:

1. The user is the owner or a member of the case. Being an instance admin is not enough.
2. The case is open.
3. The reference can be parsed.
4. The account is an active custodian of this case, compared exactly, including upper and lower case.
5. The provider exists and returns the item for this custodian.
6. If it does not and the provider is `files`: the latest preserved copy linked to this case's custodian row.

| Failed step | Answer |
|---|---|
| 1 | Same 404 as for an unknown case |
| 2 | 409 `case_closed` |
| 3 to 5 | 404 `not_available`: "Not available in this case" |
| 5 or 6, if the item is in a result set or tag of this case | 410 `gone`: "No longer available" |

Steps 3 and 4 make no call that depends on whether the account exists. Every 404 `not_available` is written to the case log.
