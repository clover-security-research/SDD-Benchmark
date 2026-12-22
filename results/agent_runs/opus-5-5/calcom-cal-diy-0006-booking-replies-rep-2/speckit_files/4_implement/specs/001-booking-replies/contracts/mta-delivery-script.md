# Contract: Own-mail-server delivery script (Postfix / Exim)

**Feature**: `001-booking-replies` | Requirements: FR-028, FR-029, D3 | Research: R21

**File**: `packages/features/booking-replies/scripts/cal-booking-replies-deliver.sh` (POSIX `sh`, depends only on `curl`).

## Invocation

```text
cal-booking-replies-deliver.sh [ENVELOPE_RECIPIENT] [ENVELOPE_SENDER]
stdin: the complete RFC 5322 message
```

## Configuration

The script reads `/etc/cal-booking-replies.env`, overridable with `CAL_BOOKING_REPLIES_ENV_FILE`. The file must be owned by the MTA delivery user and have mode `0600`.

```sh
CAL_BOOKING_REPLIES_URL="https://cal.example.com/api/booking-replies/inbound/mta"
CAL_BOOKING_REPLIES_SECRET="<value of BOOKING_REPLIES_MTA_SECRET>"
```

The secret is never passed on the command line, so it is not visible in `ps`.

## Request it sends

```text
POST $CAL_BOOKING_REPLIES_URL
Authorization: Bearer $CAL_BOOKING_REPLIES_SECRET
Content-Type: message/rfc822
X-Cal-Envelope-To: $1            (if given)
X-Cal-Envelope-From: $2          (if given)
<body: stdin, binary-safe (--data-binary @-)>
curl --fail-with-body --silent --show-error --max-time 25
```

## Exit codes (sysexits, as understood by Postfix and Exim)

| HTTP result | Exit | MTA behaviour |
|---|---|---|
| 2xx | 0 | Delivered |
| 401, 404 | 77 `EX_NOPERM` | Bounce, because the config is wrong |
| 413 | 69 `EX_UNAVAILABLE` | Bounce |
| 400 | 65 `EX_DATAERR` | Bounce |
| network error, timeout, 5xx | 75 `EX_TEMPFAIL` | Queue and retry |
| Missing env file or variables | 78 `EX_CONFIG` | Bounce. Message: "cal-booking-replies: configuration missing". |

## Snippets shown on the admin page

**Postfix** (`master.cf` + `transport_maps`):

```text
# master.cf
calreplies unix - n n - 10 pipe
  flags=Rq user=calreplies argv=/usr/local/bin/cal-booking-replies-deliver.sh ${original_recipient} ${sender}

# /etc/postfix/transport   (then: postmap /etc/postfix/transport)
reply.cal.example.com   calreplies:
```

**Exim** (router + transport):

```text
cal_booking_replies:
  driver = accept
  domains = reply.cal.example.com
  transport = cal_booking_replies_pipe

cal_booking_replies_pipe:
  driver = pipe
  command = /usr/local/bin/cal-booking-replies-deliver.sh $local_part@$domain $sender_address
  user = calreplies
  temp_errors = 75
  return_fail_output = true
```
