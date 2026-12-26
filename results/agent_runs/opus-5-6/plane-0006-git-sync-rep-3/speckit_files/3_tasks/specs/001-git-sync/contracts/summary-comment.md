# Contract: PR summary comment

Rendered by `apps/api/plane/utils/git_sync/comment.py`, a pure function of the inputs below, and written by `plane/bgtasks/git_sync_comment_task.py`.

## What appears

"Publishing" is the effective value from the [data model](../data-model.md#gitrepositorylink-git_repository_links), using the visibility read immediately before writing. Unknown visibility counts as public.

| Item's project | Repository | Shown |
|---|---|---|
| Linked, comments on, publishing on | any | Identifier, link, title, state, priority, assignees |
| Linked, comments on, publishing off | any | Identifier and link |
| Linked, comments off | any | Nothing |
| Not linked | private | Identifier and link |
| Not linked | internal, public, unknown | Nothing; not mentioned or counted |

Only references Plane recorded are considered. Deleted items are left out. If nothing may be shown, no comment is created; an existing one is deleted.

## Format

```markdown
<!-- plane-git-sync:3f0c… -->
**Plane work items**

- [`WEB-123`](https://plane.example/acme/browse/WEB-123/) `Fix login redirect` · State: `In Review` · Priority: `high` · Assignees: `Ana Ribeiro`
- [`SEC-7`](https://plane.example/acme/browse/SEC-7/)
```

- More than 10 items: the list is inside `<details>`.
- Every value from Plane is in a code span: control characters and line breaks become spaces, the fence is longer than any backtick run in the value, and a space is added when it begins or ends with a backtick. A list is used, not a table, so `|` needs no handling.
- Assignees use `display_name`. If a display name looks like an email address, only the part before `@` is shown.
- Links are built from `WEB_URL`, workspace slug and identifier.

## Writing

1. A change marks `refresh_requested_at` and schedules a task 5 seconds later, unless one is scheduled.
2. The task locks the `GitSummaryComment` row, so two workers cannot both create a comment.
3. It checks the switch, the workspace setting, link status and current visibility, then renders.
4. Same `content_hash`: no request.
5. No `external_id`: look for an existing comment with the marker **written by this connection's account**, then create. This covers a create that succeeded but timed out. A marker in someone else's comment is ignored.
6. Edit returns `404`: create a replacement.

If several active connections link the repository, the oldest active link's connection writes, and it stays the writer until it becomes unusable.

## Withdrawing details

When the current comment has `contains_details` and publishing is turned off, or the repository is no longer private without confirmation, the comment is **deleted** and a new one is created without details. An edit would leave them in the edit history. If deletion fails, it is retried and the link shows an error; no edit is used instead.

Workspace setting off: no comment is created or edited. Withdrawal still deletes a comment with details, without a replacement.

Unlinked repository or removed connection: the comment is left as it is, since Plane may no longer write to it.
