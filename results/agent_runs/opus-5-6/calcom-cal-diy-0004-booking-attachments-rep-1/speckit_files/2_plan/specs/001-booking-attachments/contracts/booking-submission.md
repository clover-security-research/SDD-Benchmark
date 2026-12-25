# Contract: Attachments question and booking submission

## Question in `EventType.bookingFields`

```json
{
  "type": "attachments",
  "name": "attachments",
  "label": "Your resume",
  "required": true,
  "attachments": { "maxFiles": 3, "allowLinks": true }
}
```

| Rule | Value |
|---|---|
| `maxFiles` | 1 to 5, default 3 |
| `allowLinks` | Default `true` |
| Per event type | One at most, checked when the event type is saved |
| Feature off | Removed from the public event and not enforced |
| Platform atoms | Not shown |
| API v2 event type output | Returned as the existing `unknown` field type, so the API doesn't change |
| Reschedule form | Not shown or enforced |

## Entries

The browser sends the question's answer to `/api/book/event` or `/api/book/recurring-event`:

```json
{
  "responses": {
    "attachments": [
      { "kind": "upload", "ref": "<from the staged route>" },
      { "kind": "link", "url": "https://…" }
    ]
  }
}
```

`Entry` is one of these two shapes, and nothing else. Links are at most 2,048 characters, `http` or `https`, with no username or password.

## Server handling

1. Take the answer out of `responses` before anything logs, stores or forwards it.
2. If the caller didn't come through a web booking route: ignore `required`, and refuse any entries.
3. Check required, maximum, links allowed, and the rate limit. Problems return `400` against the question's name.
4. In the transaction that creates the booking or seat:
   - claim every upload, or fail the whole booking;
   - create link entries as `PENDING`;
   - copy resources, unless the session already has them;
   - on a reschedule, move existing files instead.
5. After commit, start imports without delaying the response.

| Case | Result |
|---|---|
| An upload can't be claimed | No booking; message on the question; other uploads stay claimable |
| Booking creation fails | Nothing is attached; uploads stay claimable |
| Existing booking returned for the same attendee | Uploads aren't used |
| Recurring series | Each occurrence gets its own entries from the same uploads |
| Reschedule request containing entries | `400` |

`Booking.responses` and `BookingSeat.data.responses` never contain the question's answer.
