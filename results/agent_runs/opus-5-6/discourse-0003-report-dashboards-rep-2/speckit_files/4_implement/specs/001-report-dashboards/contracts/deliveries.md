# Contract: Deliveries

Members get a PM from the system user. Email-only recipients get an email of type `data_explorer_delivery`. Both use the same content and are sent to one recipient at a time.

## Content, in order

1. **Subject**: `[<site title>] <tile or dashboard title> — <date>`, with the date in the recipient's timezone. The dashboard title is "<group full name or name> dashboard".
2. **First delivery to a colleague**: who added them, and that they can unsubscribe.
3. **For each permitted tile, in dashboard order**:
   - the title and "Refreshed <time>", with a note if the latest refresh failed;
   - for `table` and `table_csv`, up to 100 rows. Charts are tables. Then "Showing 100 of N rows" where it applies;
   - or "The result is not available yet".
4. **Why you receive this**, and the **Manage this subscription** link, always last.

## Rules

- Access is checked when the message is built. Members get tiles they can see; email-only recipients get group reports only. Hidden, waiting, rejected and unavailable tiles are left out without mention.
- Cards become names or titles only if this recipient may see the object. Email-only recipients count as signed-out visitors. Otherwise the plain value is shown.
- Tables are HTML with escaped cells. Cells are cut at 200 characters, and a tile's table at 50 KB with the same "more rows" note.
- **Not sent** when: nothing is permitted; or **Skip when empty** is on and every permitted tile has a result with no rows. A tile without a result does not count as empty.

## CSV

- One file per tile, `<tile-title>-<date>.csv`, with all stored rows and formula-safe text.
- PM: uploaded and linked. If `csv` is no longer an authorized extension, the table is sent instead with a note.
- Email: attached, up to `email_total_attachment_size_limit_kb` when it is set, and 10 MB otherwise. Files that do not fit are named in the message.

## Email headers

`List-Unsubscribe: <manage link>`. `List-Unsubscribe-Post` is **not** sent: it allows one-click changes without opening the page, which FR-037 rules out.

## Other messages, all PMs from the system user

| When | To | Contains |
|---|---|---|
| A colleague is added | the responsible manager | who added whom, and a link to the recipient list |
| An import has waiting reports | the admins group, once per import | requester, group, count, review link; no SQL |
| Waiting reports are decided | the person who imported | which tiles were approved or rejected |

A borrowed tile that stops refreshing, and outside access that stops, are shown on the dashboard to managers rather than sent.
