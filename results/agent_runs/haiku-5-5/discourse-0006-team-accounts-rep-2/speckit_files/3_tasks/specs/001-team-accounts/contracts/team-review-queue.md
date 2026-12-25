# Contract: Team Review Queue

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) (R-8)

Held team posts use the existing reviewable endpoints. This contract records the visibility and action rules that are added for team managers.

## List held team posts

Existing endpoint: `GET /review.json` (reviewable list).

**Visibility rule (new branch)**: a reviewable with `target_created_by_id` equal to a team account's `user_id` is listed for a user only if that user is an owner of the team's group, or staff. Writers, who are members but not owners, do not see it (FR-019). The existing moderator and category-moderator branches are unchanged.

**Response additions**: each held team reviewable includes `team_account` (`{ "id", "username", "name" }`) so the queue can label it. The writer is included as `team_writer` only for managers and staff. The community never sees held posts (SC-004).

## Approve or reject a held team post

Existing actions: `PUT /review/:id/perform/approve_post.json` and `PUT /review/:id/perform/reject_post.json`.

**Authorization rule (new)**: a team manager may perform `approve_post`, `reject_post`, `revise_and_reject_post` and the note actions on a held team post. Staff may do the same. Writers may not (FR-020).

**Behaviour**
- Approve: `ReviewableQueuedPost#perform_approve_post` creates the post as the team account (R-8), with the writer from `payload.team_writer_id` recorded in `team_post_authorships`. The post is published at approval time (FR-020). The response is the existing success result with the created post.
- Reject: the post is not published. The writer receives a notification of the outcome (spec Assumptions, rejection notifies the writer). The team account is not notified of a rejection.

**Responses**: as the existing reviewable actions: `200` with the updated reviewable; `403` for writers; `404` for a reviewable not visible to the caller.

## Metrics (SC-009)

Approval latency is recorded per team from `reviewable.created_at` to the decision time. It is exposed in the team's settings read (`GET /team-accounts/:id.json`) as `review_latency_median_seconds` (median of decisions in the last 30 days, or `null`).
