# Contract: PR summary comment

One per PR per workspace, written through the connection of the oldest usable link that has comments enabled.

## Content by item

Evaluated at every write, using visibility read from the provider immediately before. Unknown counts as non-private.

| Item's project | Private | Non-private |
|---|---|---|
| Links the repository | Full | Identifier and link; full if that project's link has `public_details_enabled` |
| Does not link it | Identifier and link | Omitted |

An item mentioned by an outside contributor in an unlinked project has no stored reference, so it cannot appear.

## Format

```markdown
<!-- plane-git-sync:3f0c… -->
**Plane work items**

- [WEB-123](https://plane.example.com/acme/browse/WEB-123) · `Fix login redirect` · `In Review` · High · `Ana Ribeiro`
- [OPS-9](https://plane.example.com/acme/browse/OPS-9)
```

- More than 10 items: the list is wrapped in `<details>`.
- Item text appears only in code spans; the fence is longer than any run of backticks in the text, and control characters and newlines become spaces.
- No email addresses. A display name containing `@` is replaced by the person's first and last name, or left out.
- Links are built from the instance's base URL, never from item text.

## Writes

| Situation | Action |
|---|---|
| Items to show, no comment yet | Create, after looking for an existing marker written by the same account |
| Body changed | Edit in place |
| Less detail allowed than before | **Delete, then create** (edit history would keep the old text) |
| No items left to show | Edit to "No work items referenced"; delete if less detail is allowed |
| Comment deleted on the host | Create one replacement at the next update |
| Comments off (workspace or link) | No writes, except reductions |

If deletion fails, the comment is edited to the reduced form and the log records that history may remain. After a connection is removed Plane can no longer change its comments, and the removal dialog says so.
