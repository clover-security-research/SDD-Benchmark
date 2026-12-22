# Contract: PR/MR summary comment (outbound, visible on the provider)

There is one comment per PR/MR (FR-033). It is identified by the stored `provider_comment_id` plus a hidden marker. It is posted through the connection of the earliest-created active link that produced references.

- GitHub: `POST/PATCH /repos/{o}/{r}/issues/{number}/comments[/{id}]`
- GitLab: `POST/PUT /projects/{id}/merge_requests/{iid}/notes[/{note_id}]`

## Body: private or internal repository, or public with `public_full_details`

```markdown
<!-- plane-git-sync:3f1c… -->
### Plane work items

| Work item | Title | State | Priority | Assignees |
|---|---|---|---|---|
| [WEB-123](https://app.plane.so/acme/browse/WEB-123/) | Fix login redirect | In Review | High | Ana, Kofi |
| [API-7](https://app.plane.so/acme/browse/API-7/) | Token refresh | Done | Medium | — |

<sub>Updated by Plane Git Sync</sub>
```

## Body: public repository (default)

```markdown
<!-- plane-git-sync:3f1c… -->
### Plane work items

| Work item | State |
|---|---|
| [WEB-123](…) | In Review |
```

## More than 10 items (FR-035)

```markdown
<details><summary>14 Plane work items (3 In Review, 9 Todo, 2 Done)</summary>

| … table as above … |

</details>
```

## Rules

- Only items in projects that linked the repository are listed (FR-022). Deleted and archived items are omitted.
- Titles and names are Markdown-escaped (`|`, `<`, `>`, `[`, `]`, backticks, `@` mentions neutralized with a zero-width joiner) so that nobody can inject content or ping users.
- Links use `WEB_URL` + `/{workspace_slug}/browse/{IDENT}-{seq}/`.
- `fingerprint = sha256(body)`. If it is unchanged, no API call is made (FR-036).
- Debounce: at most one edit per PR per 5-second window.
- A 404 on edit means the comment is POSTed again, and the new id is stored.
- When references drop to zero, the comment is edited to "No Plane work items are linked to this pull request." It is not deleted, which keeps the single-comment invariant.
- When the workspace toggle is off (FR-037) or the connection is not `connected`, no calls are made.
