# Contract: Party and Public Endpoints

Conventional JSON endpoints, not the JSON:API Kit. When appeals are disabled every path returns 404. All state changes require CSRF. `:reference` matches `DSA-\d{4}-\d{6,}`.

**Who may call**: *Party* means a signed-in member, an appeal-mode member, or a guest with a valid case cookie, resolved to an active `appeal_parties` row for that case. Anyone else gets the uniform refusal below. Writes are refused while impersonating.

## Public

| Endpoint | Purpose | Response |
|---|---|---|
| `GET /appeals` | My appeals, or the join form | HTML app |
| `GET /appeals/:reference` | Case page | HTML app; same shell whether or not the case exists |
| `GET /appeals/register` | Register. Params `year`, `outcome`, `page` | HTML app or 200 JSON; 404 if the register is off |
| `POST /appeals/access/code` | `{reference, email}` | Always 202 `{token}` after format validation |
| `POST /appeals/access/verify` | `{reference, email, token, code, key?, name?, organisation?}` | 200 `{reference}` and case cookie, or uniform refusal |
| `POST /appeals/access/join` | Signed-in member with a verified account email: `{reference, key?}` | Same as verify |

`POST access/*` is refused in appeal mode; the member already reaches their own cases by signing in. A value like `DSA-412` returns 422 `notice_reference`, based on format only.

**Uniform refusal**: status 422, `{"error_type":"appeal_access_refused","errors":["…"]}`. It is byte-identical for an unknown case, wrong code, wrong key, unmatched email and withdrawn access. Rate limiting returns the usual 429, keyed so that it does not depend on the case existing.

**Register row**

```json
{ "reference": "DSA-2027-000412", "decision_date": "2027-03-04", "decision_type": "post_hidden",
  "community_rule": "No spam", "appealed": true, "outcome": "overturned", "days_to_decision": 4 }
```

`community_rule` and `outcome` may be null. These are the only fields. The response is `{entries, more, total, years}`.

## Party

| Endpoint | Purpose | Response |
|---|---|---|
| `GET /appeals/mine.json` | Own appealable decisions and cases. Members only | 200 list: `reference`, `decision_type`, `status`, `deadline` |
| `GET /appeals/cases/:reference.json` | Case | 200 case payload |
| `GET /appeals/cases/:reference/updates.json?after=ID` | Poll | 200 new messages and status |
| `POST /appeals/cases/:reference/filing` | `{raw, links[], file_ids[]}` | 201; 409 already filed; 422 invalid or past the deadline |
| `POST /appeals/cases/:reference/messages` | Same body | 201; 409 if decided |
| `POST /appeals/cases/:reference/preview` | `{raw, links[]}` | 200 `{cooked, evidence[]}` |
| `PUT /appeals/cases/:reference/draft` | `{raw, links[], file_ids[]}` | 204 |
| `POST /appeals/cases/:reference/files` | Multipart upload | 201 `{id, filename, filesize, url}` |
| `GET /appeals/cases/:reference/files/:id` | File. Refused by XHR | Bytes, `private, no-store` |
| `GET /appeals/cases/:reference/media/:sha1` | Secure upload in a snapshot this viewer may see | Bytes or signed redirect |
| `GET /appeals/cases/:reference/case-file` | Case file | HTML download, self-contained, plus links to files |
| `DELETE /appeals/cases/:reference/representatives/:id` | End a representative's access | 204 |
| `POST /appeals/cases/:reference/key` | Replace own key | 200 `{key}` |
| `DELETE /appeals/cases/:reference/access` | Forget this browser | 204 |
| `GET /appeals/notifications.json`, `PUT …/read` | Appeal-mode notifications, own cases only | 200, 204 |

On a rejected submission the client keeps the text; the server never clears a draft unless a submission succeeds.

**Case payload (all keys a party may receive)**

```json
{
  "reference": "DSA-2027-000412",
  "status": "open",
  "deadline": "2027-08-31T10:00:00Z",
  "can_file": false, "can_post": true,
  "you": { "role": "affected_member", "key": "7K2QF-9XW4M" },
  "decision": {
    "type": "post_hidden", "date": "2027-03-04T10:00:00Z",
    "community_rule": { "ground": "No spam", "explanation": "…" },
    "facts": "…", "account": "jonas", "ends_at": null,
    "content": { "title": "…", "cooked": "…", "created_at": "…" }
  },
  "messages": [
    { "id": 1, "from": "affected_member", "own": true, "cooked": "…", "created_at": "…", "evidence": [] },
    { "id": 2, "from": "team", "signature": "The Northfield moderation team", "cooked": "…", "created_at": "…", "evidence": [] }
  ],
  "representatives": [ { "id": 9, "name": "Sami", "organisation": "Harbour Union", "joined_at": "…" } ],
  "outcome": { "type": "overturned", "reason": "…", "date": "…", "modified_until": null, "state": "applied" },
  "dispute_settlement_links": [ { "name": "…", "url": "https://…" } ]
}
```

- Before filing, `status` is `not_filed`. `community_rule` is null until classified. `content` is `{ "unavailable": true }` where FR-023 withholds it; the submitter also gets `report: {url, explanation}`.
- `you.role` is `affected_member`, `notice_submitter`, `representative_affected_member` or `representative_notice_submitter`. `you.draft` is `{raw, links, files}` when there is one.
- `ends_at` is only sent to the affected member's side. `outcome` also has `signature`.
- `/updates.json` returns `reference`, `status`, `can_file`, `can_post`, `outcome` and new `messages`.
- `error_type` of refused submissions: `already_filed`, `past_deadline`, `cannot_file`, `not_filed` or `closed`.
- `you.key` is omitted for representatives and while impersonating. `representatives` lists only the caller's own.
- `outcome.state` is one of `pending`, `applied`, `nothing_to_apply`, `follow_up`. `failed` is reported to parties as `pending`.
- Message `id` is the per-appeal `number`, which skips internal notes, so gaps reveal nothing.

**Evidence item**

| Kind | Shape |
|---|---|
| File | `{id, kind:"file", filename, filesize, url}` |
| External link | `{id, kind:"external_link", url}` |
| Forum link, visible | `{id, kind:"forum_link", card:{author, created_at, category, cooked}}` |
| Forum link, not visible | `{id, kind:"forum_link", unavailable:true}`, identical in every case |
| Removed | `{id, removed:true}` |

**Must never appear in any party response, notification, email or case file**: usernames, IDs, avatars or titles of staff or flaggers; opposing party names or emails; assignment, team, recommendation or internal note data; category names the viewer may not see; application errors.

## Rate limits

| Action | Limit |
|---|---|
| Code request | 5/hour per email, 10/hour per IP, 20/hour per reference |
| Verify or join | 5 per token, 10/hour per email, 20/hour per IP, 30/hour per reference |
| Messages | 20/hour per party |
| Files | 20/hour per party; 100 MB per case |
| Preview | 30/minute per party |
| Case file | 10/hour per party |
