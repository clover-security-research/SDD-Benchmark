# Contract: Reading Calendar Addresses

`apps/api/plane/utils/calendar_fetch.py`, called only from `plane/bgtasks/calendar_sync_task.py`. Covers FR-039 to FR-050.

## Destination rules

Applied to the original address and again to each redirect (at most 5), on **every** address the name resolves to. The connection is then made to a checked address by `url_security`'s pinning, without a second lookup.

| Order | Check | Result |
|---|---|---|
| 1 | Scheme is `http` or `https` (`webcal` is changed to `https` on saving) | otherwise refuse |
| 2 | Address, or an IPv4 address embedded in it, is on the **never** list | refuse, whatever the allow list says |
| 3 | Self-managed, and host or address is on `TIME_TRACKING_CALENDAR_ALLOWLIST` | allow, marked `internal` |
| 4 | `is_blocked_ip` | refuse |
| 5 | Anything else | allow, marked `public` |

**Never list**: loopback, link-local, unspecified, multicast and broadcast ranges in IPv4 and IPv6; `169.254.0.0/16`, `fd00:ec2::254`, `100.100.100.200`, `168.63.129.16`, `192.0.0.192` (cloud metadata services).

- A host on the allow list is matched exactly, ignoring case and a trailing dot. No wildcards.
- `WEBHOOK_ALLOWED_IPS` and `WEBHOOK_ALLOWED_HOSTS` are not consulted.
- Proxies and `.netrc` are ignored (existing behaviour). TLS certificates are verified.
- Credentials in the address are sent only to the original host, not to a redirect target.
- Entries inside a never-listed range, and all-address ranges (`0.0.0.0/0`, `::/0`), are rejected when the instance admin saves. A wider range that merely overlaps the never list is accepted, and check 2 still applies.

Saving an address runs checks 1–5 in the request, without contacting the server, so the person hears at once. The same checks run again at each read.

## Limits

| Limit | Value |
|---|---|
| Whole read, including redirects and parsing | 20 s soft, 30 s hard (Celery task limits) |
| Body, after decompression | 5 MB; the body of a redirect is never read |
| Events after expansion | 500 per feed, in the current and previous ISO week of the person's timezone |
| Recurrence | `SECONDLY` and `MINUTELY` rules skipped; series are skipped once a calendar needs more than 500,000 repetitions up to the end of the two weeks; events inside other components are ignored |
| Schedule | every 15 minutes, one task per feed, expiring before the next round |
| Sync now | once per minute per person, `429 sync_too_soon` with seconds left |
| Failures in a row before pausing | 10, one notification |

One lock per feed prevents parallel reads, and one lock per person allows one read at a time over all their workspaces. A result is saved only if the feed still exists with the same `url_revision`.

## What the owner sees after a failure

| Case | Status | Cause | Extract |
|---|---|---|---|
| Final address public, HTTP error or not a calendar | yes | yes | first 2,048 bytes, as a JSON string shown in a text-only element |
| Final address `internal` | yes | yes, e.g. `sign_in_page` | never stored |
| Address refused, at any hop | no | `address_not_allowed`: "This address can't be used" | no |
| Name not found | no | `address_not_allowed`, so internal names cannot be probed | no |
| Timeout, TLS or connection failure | no | `timeout`, `tls_error`, `unreachable` | no |
| Too large | yes | `too_large` | no |

For a refused redirect the status and headers of earlier hops are not shown either.

Codes: `address_not_allowed`, `timeout`, `tls_error`, `unreachable`, `http_error`, `sign_in_page`, `not_a_calendar`, `too_large`, `too_many_redirects`.

## Secrecy of the address

- Encrypted at rest, decrypted only inside the task. Task arguments contain the feed ID only.
- Exceptions from fetching are turned into a code. They are never logged, re-raised, or passed to `log_exception`, because their text contains the address.
- API responses have `host` only. The PUT response does not repeat the address.
- The endpoints exist only in the session-authenticated app API, so bodies are not stored in `APIActivityLog`.

## Events to suggestions

- Skipped: all-day, `TRANSP:TRANSPARENT`, `STATUS:CANCELLED`, zero length. Longer than 1,440 minutes is cut to 1,440. Times without a zone use the person's timezone.
- The event key is stable for UID plus recurrence ID, so moved events update their pending suggestion.
- Pending suggestions that are no longer in the calendar are deleted after a successful read only. Converted ones are never changed.
- Identifiers such as `KF-142` are looked for in title and description and resolved with `resolve_work_item`. The first one the person can open is used. Others leave no trace. The description is not stored.
- Conversion takes a work item, date and minutes defaults from the suggestion, and writes a blank description. A second conversion gets `409 already_converted`.
