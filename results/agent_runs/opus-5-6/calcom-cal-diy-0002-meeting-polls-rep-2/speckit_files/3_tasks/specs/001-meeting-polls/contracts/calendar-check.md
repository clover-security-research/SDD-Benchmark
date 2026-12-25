# Contract: calendar check

Endpoint: `polls.checkCalendar`. Service: `CalendarCheckService`, using `SafeCalendarFetcher` and `icsBusyParser` in `packages/features/polls`.

## Input

```ts
type CalendarCheckInput = {
  pollUid: string;
  timeZone: string;                       // IANA zone of the participant
  source: { type: "link"; url: string } | { type: "connected" }; // connected needs a signed-in user
};
```

Allowed when the feature and calendar check are on, the poll phase is `OPEN`, and the viewer may answer. Invited-only polls need a recognised participant.

## Result

```ts
type CalendarCheckResult =
  | { status: "ok"; times: { optionUid: string; busy: boolean | null }[] } // null = could not tell
  | { status: "unavailable" }
  | { status: "not_a_calendar"; preview: string }       // public hosts only
  | { status: "not_a_calendar"; contentKind: ContentKind } // an approved internal host was contacted
  | { status: "disabled" | "not_allowed" | "rate_limited" };
type ContentKind = "web_page" | "json" | "image" | "text" | "empty" | "other";
```

- The dialog prefills `true` as No and `false` as Yes, and leaves `null` blank. Nothing is saved.
- `unavailable` covers refused, unresolved, unreachable, TLS failure, HTTP error, too large and timed out. All use one message: "We couldn't reach this calendar. If it is on an internal network, an administrator needs to approve it."
- An HTTP error counts as `unavailable` even if it has a body, so error pages are not previewed.
- `preview` is at most 300 characters with control characters removed, shown as plain text.

## Fetch rules

For the first address and each of up to 5 redirects:

1. Convert `webcal://` to `https://`. Allow only `http` and `https`. Refuse credentials in the URL.
2. Look up the host in the approved list by exact name and port.
3. Resolve all addresses. IP addresses written directly in the URL are checked the same way, because no lookup runs for them.
4. If any address is always refused, stop. If the host is not approved and any address is not public, stop.
5. Connect to a checked address only. Keep the original host name for TLS and the `Host` header. Do not reuse connections.
6. Confirm that the connected socket's remote address is the checked one.

One 10-second timer and one 5 MB counter cover resolution, all redirects, download and parsing. The approved list is read at the start of each check. A redirect from an approved host to an unapproved internal host is refused.

If any host contacted was approved as internal, or any address was not public, the internal result variant is used.

## Busy rules

A time is busy if an event overlaps it: `eventStart < end && eventEnd > start`.

| Event | Treatment |
|---|---|
| `STATUS:CANCELLED`, `TRANSP:TRANSPARENT`, or Microsoft busy status `FREE` | Ignored |
| `VFREEBUSY` periods | Busy unless marked `FREE` |
| Recurring | Expanded from its true start. `EXDATE`, `RDATE` and changed occurrences are applied |
| All-day | Midnight to midnight in the participant's zone |
| No zone given | Participant's zone |
| No end | `DURATION` if present. Otherwise the whole day for a date, or zero length |

An event is expanded for at most 10,000 occurrences. If that is not enough to reach the poll's last time, times after the last expanded occurrence are `null`.

## Logging

One line per check: poll uid, host name, status, duration and size. Never the path, query, content or redirect addresses beyond their host names. Errors passed to Sentry must have the URL removed.

## Required tests

- Loopback, private, link-local, metadata, IPv4-in-IPv6, decimal and hex forms, trailing dot, and mixed public and private DNS answers.
- A name that resolves to a public address first and a private one second. Check that no connection reaches the private server.
- Redirects from public to private, from approved to unapproved, and a sixth redirect.
- Slow headers, slow body, endless body, compressed body, and wrong certificate.
- Sample files from Google, iCloud, Outlook, Nextcloud, Fastmail and Proton, including a daylight-saving change and a two-week recurrence.
