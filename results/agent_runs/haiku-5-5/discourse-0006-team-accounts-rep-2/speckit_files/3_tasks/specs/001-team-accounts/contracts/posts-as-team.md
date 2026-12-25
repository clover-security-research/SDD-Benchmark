# Contract: Posting and Editing as the Team

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) (R-6, R-7)

These use existing post endpoints, with one new optional parameter for creation. Editing needs no new parameter because the post's owner identifies it as a team post.

## Create a topic or reply as the team

Existing endpoints: `POST /t.json` (new topic) and `POST /posts.json` (reply).

**New request parameter**: `team_account_id` (integer, optional).

```json
{
  "title": "Office hours change",
  "raw": "From next week ...",
  "category": 4,
  "team_account_id": 77
}
```

**Server rules**
- If `team_account_id` is absent, the request behaves exactly as today.
- If present, the caller must be a member of the team group (writer or manager) (FR-010), otherwise `403` and the team is not revealed.
- The post is created by `PostCreator` as the team account, with `team_writer` set to the caller (R-6). Rate limits and slow mode are the team's (FR-012).
- For a new topic, the category must be one of the team's categories (FR-010). For a reply, the topic must be one the team account can post in, not necessarily a team category (FR-013).
- If the team has review on and the caller is a writer (not a manager), the response is the existing "queued for review" response; the post is held (FR-019).

**Responses**
- `200` (reply) or `200` (new topic) with the post as the team (`user_id` = team account). The writer is included only for team members and staff (`team_written_by`, see `team-review-queue.md` and the serializer rules in `../research.md` R-10).
- The existing queued response (`action: "enqueued"`, with the pending review count) when held. The writer is told the post is awaiting review (spec US4 scenario 1).
- `403` caller not a member of the team, or the team cannot post there (for a new topic, not in a team category; for a reply, the team guardian refuses).
- `422` team account suspended, or invalid category.

## Edit a team post

Existing endpoint: `PUT /posts/:id.json`.

**No new parameter.** The post's owner is the team account, so the server recognises a team post, and treats the caller as a writer or manager of that team.

**Server rules**
- Caller must be a writer or manager of the post's team (FR-014). Others get `403`.
- Edit rules (time limit, grace period, locked posts) are evaluated against the team account's guardian (FR-015).
- The revision records the caller as editor (FR-017).
- Edits are not held for review, even when review is on (FR-022).

**Responses**: as the existing post update response, with the post's `user_id` the team account. `team_written_by` is present only for team members and staff.

## Load raw text for editing

Existing endpoint: `GET /posts/:id.json` and the raw endpoint used by the composer.

**Rule**: for a team post, the raw text is returned to team writers and managers (FR-016) and to staff, using the team guardian's `can_edit_post?` in addition to the existing `can_see` checks. Community members see the rendered post only, as today.

## Errors

| Status | When | `error_type` |
|---|---|---|
| `403` | Not a member of the team | `not_team_member` |
| `403` | Team cannot act on this topic | `team_cannot_post` |
| `403` | Edit refused by the team's edit rules | (existing edit errors) |
| `422` | Category not a team category, for new topics | `category_not_allowed` |
