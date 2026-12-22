# Contract: Inbound message processing

`ProcessInboundEmailTask` (plugin `inbound-email`, `attempts: 3`, exponential backoff 30 s → 2 min → 8 min).

## Task input (persisted in the queue — keep readers backward compatible)

```ts
interface ProcessInboundEmailTaskInput {
  provider: "ses" | "mailgun";
  providerMessageId: string;
  receivedAt: string; // ISO
  recipients: string[]; // lowercased envelope recipients
  envelopeSender: string | null;
  location:
    | { type: "s3"; bucket: string; key: string }
    | { type: "url"; url: string }
    | { type: "rejected"; reason: "storage_not_allowed" };
  providerChecks: {
    spf?: string;
    dkim?: string;
    dmarc?: string; // SES only
  };
}
```

## Pipeline per message

1. Read raw MIME with the byte cap (`too_large` on overflow). Parse with `mailparser`.
2. Compute `MailChecks` (research R7, R8).
3. For each recipient whose domain equals `INBOUND_EMAIL_DOMAIN`, independently (edge case: several addresses):
   1. Classify local part: `reply+<token>` → reply pipeline; otherwise collection pipeline. Unknown → ignored (no log row; no team known).
   2. Insert `InboundEmail` by `dedupeKey` (`ON CONFLICT DO NOTHING`). Existing terminal row → skip (US1-7).
   3. Run the pipeline; write the terminal status under a row lock.

## Collection pipeline (decision table)

Evaluated in order; first match wins.

| # | Condition | Result |
|---|---|---|
| 1 | Token unknown | ignored (no row) |
| 2 | Address disabled, collection archived/deleted, workspace `emailIn` off, or cloud flag missing | dropped `address_disabled` / `feature_disabled` |
| 3 | `From` has no exact case-insensitive match to an active user in the address's team | dropped `unknown_sender`; nothing sent |
| 4 | Rate limit (address, then sender) exceeded | failed `rate_limited` |
| 5 | `!mailChecks.verified` | dropped `sender_not_verified`; `InboundEmailNotFiledEmail` to matched user's account email |
| 6 | `!can(sender, "read", collection)` | dropped `not_allowed`; no confirmation |
| 7 | `+<page>` resolves to an eligible page (published, not archived/deleted, same collection, sender can read) and sender can `update` it | append as sender → `appended` |
| 8 | as 7 but sender cannot update, owner active and `can(owner, "update", page)` | append as owner, attributed to sender → `appended` |
| 9 | `can(sender, "createDocument", collection)` (existing Collection ability in `server/policies/collection.ts`) | new page as sender → `filed` |
| 10 | Owner active and can create documents in the collection | new page as owner, attributed "Sent by <sender> via email" → `filed` |
| 11 | Otherwise | dropped `owner_lacks_access` (shown as Not allowed; managers prompted) |

Rows 7–8 failing silently fall through to 9–11 (FR-024: never reveal page existence). Confirmation (`InboundEmailFiledEmail`) is sent `afterCommit` to `sender.email` from the database. For appends it includes the title, link and the paragraph above the new section; for fall-through new pages it includes only the new page.

## Reply pipeline

| # | Condition | Result |
|---|---|---|
| 1 | Token MAC invalid or thread missing/deleted, document deleted | dropped `invalid_token` |
| 2 | Team `emailIn` off / cloud flag missing | dropped `feature_disabled` |
| 3 | No active user in the thread's team with `From` email | dropped `unknown_sender` |
| 4 | Rate limit (sender) | failed `rate_limited` |
| 5 | Not verified | dropped `sender_not_verified` + notice |
| 6 | Commenting disabled for the team, or `!can(sender, "comment", document)` | dropped `not_allowed` |
| 7 | Stripped body empty | dropped `empty_reply` |
| 8 | Otherwise | `commentReplier` → reply in thread (reopen if resolved) → `replied` |

## Created page shape

1. Title: subject, or `Untitled email from <sender name> — <YYYY-MM-DD>`.
2. Paragraph: "Sent by <sender name> via email" is rendered by the page header from `sourceMetadata.email` (not inserted into the body for new pages). For appends a paragraph "Sent by <sender name> via email" is inserted under the section heading.
3. Converted body.
4. Attachments as `attachment` nodes; a final paragraph listing skipped file names when any.
5. `Document` created through `documentCreator` with `publish: true`, `collectionId`, no `parentDocumentId`, `sourceMetadata.email`, `createdById = actor.id`.
