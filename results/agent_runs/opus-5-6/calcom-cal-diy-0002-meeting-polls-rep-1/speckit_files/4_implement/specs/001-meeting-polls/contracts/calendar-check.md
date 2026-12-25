# Contract: Calendar Check

`viewer.polls.checkCalendarLink`. Reasons: R10 in [research.md](../research.md). Code: `packages/features/polls/calendar-check/`.

## Who may use it

The poll is accepting answers, the check is enabled, and the viewer could answer. On invited-only polls the viewer must be recognised.

## Results

```typescript
type CalendarCheckResult =
  | { status: "OK"; times: { timeUid: string; busy: boolean }[] }
  | { status: "NOT_A_CALENDAR"; preview: string | null } // null if any address was internal
  | { status: "TOO_LARGE_OR_SLOW" }                      // public addresses only
  | { status: "UNREACHABLE" };
```

- `UNREACHABLE` covers blocked, unknown and failing addresses with one text: ask the organizer or administrator about internal calendars. No status code or network detail is returned.
- If any address in the chain was internal, a limit that is hit also gives `UNREACHABLE`.
- `preview` is at most 300 characters, decoded as text, without control characters, and shown as text.
- Nothing is saved. The form is filled in, and the person reviews and saves.

## Fetching

For the first address and **each** redirect:

1. Turn `webcal://` into `https://`. Accept only `https:`, or `http:` when host and port are approved. Refuse user names and passwords in the address.
2. Resolve the host. Every returned address must be allowed. One that is not refuses the request.
3. Connect to the resolved address, with the original host name for TLS and `Host`. Check the connected address again.
4. On 301, 302, 303, 307 or 308, start again at step 1, at most 5 times. Send no cookies, credentials or `Referer`.

| Address | Not approved | Host and port approved |
|---------|--------------|------------------------|
| Public unicast | Allowed over HTTPS | Allowed |
| Private, unique local, carrier-grade NAT | Refused | Allowed |
| Loopback, unspecified, link-local | Refused | **Refused** |
| Cloud metadata, including `168.63.129.16`, `100.100.100.200`, `fd00:ec2::254` | Refused | **Refused** |
| Multicast, reserved, or IPv4 embedded in IPv6 forms that lead to a refused address | Refused | Refused |

The end-to-end test exception in `ssrfProtection.ts` is not used here. Tests approve a host or inject the resolver.

**Limits**: 10 seconds and 5 MB across the whole chain, counted after decompression. Five checks run at once per server process; more are refused as busy.

Certificates are verified. Internal hosts with a private authority need `NODE_EXTRA_CA_CERTS`.

## Reading

| Case | Rule |
|------|------|
| `TRANSP:TRANSPARENT`, `STATUS:CANCELLED` | Not busy |
| No time zone, or all day | The participant's selected zone |
| Unknown `TZID` | `VTIMEZONE` from the file, then the participant's zone |
| `RRULE`, `RDATE`, `EXDATE`, `RECURRENCE-ID` | Applied within the poll's date range |
| Overlap | `event.start < time.end && event.end > time.start` |
| Event that cannot be read in time | The whole check is `TOO_LARGE_OR_SLOW`; a time is never shown as free by mistake |

A file without `BEGIN:VCALENDAR` is not a calendar. A calendar without events is valid, and all times are free.

Busy ranges are sorted and merged, then compared with the sorted times in one pass.

## Logging

Host, outcome, duration and size only. Never the path, query, content or participant.
