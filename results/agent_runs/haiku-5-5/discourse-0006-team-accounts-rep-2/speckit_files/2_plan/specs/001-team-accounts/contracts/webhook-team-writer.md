# Contract: Webhook Payloads for Team Posts

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) (R-14)

Applies to post creation and post edit webhooks (`post_created`, `post_edited`) serialized by `WebHookPostSerializer` (`app/serializers/web_hook_post_serializer.rb`).

## Rule

Every team post's payload has the team account as the post's `user`. The writer is added as `written_by` only when the webhook's access includes the writer's visibility, that is, the consumer's API key or webhook owner is staff or a member of the post's team group (FR-038). For any other consumer the field is omitted, not `null`.

## Shape

Non-team posts: unchanged.

Team posts, permitted consumer:

```json
{
  "post": {
    "id": 9001,
    "user": { "id": 77, "username": "Support" },
    "written_by": { "id": 12, "username": "alice" },
    "topic_id": 500,
    "raw": "...",
    "updated_at": "2027-03-01T10:00:00Z"
  }
}
```

Team posts, other consumers: `written_by` is absent.

For edit events, `written_by` names the writer of the edit (the latest revision's `user_id`) and the team account remains the `user`.

## Notes

- Webhook delivery is unchanged. Only the serializer output differs by consumer.
- Anonymous and public consumers never receive the writer (FR-035).
- Tests must cover: staff consumer sees `written_by`; team member consumer sees it; community consumer does not; edit event names the editor.
