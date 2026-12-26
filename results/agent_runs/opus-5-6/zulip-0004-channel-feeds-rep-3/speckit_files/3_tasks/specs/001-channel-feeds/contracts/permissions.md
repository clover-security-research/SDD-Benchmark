# Contract: Permissions

The server enforces every rule here. The interface uses the same rules only to decide what to show. All checks concern the person, never Feed Bot.

**Definitions**

- **Admin**: organization owner or administrator.
- **Can see**: metadata access to the channel (`access_stream_by_id(..., require_content_access=False)`).
- **Can post**: allowed to send to the channel, and to start topics there if the feed may do so (research R5).
- **Maintainer**: an admin, the creator while they can access the channel, or anyone subscribed to the channel.

| Operation                                   | Requirement                                                               |
| ------------------------------------------- | ------------------------------------------------------------------------- |
| List feeds                                  | Can see the channel; other channels' feeds are omitted                    |
| Preview a new feed                          | In `can_add_feeds_group`                                                  |
| Create                                      | In `can_add_feeds_group`, and can post                                    |
| Preview an existing feed                    | Same as changing its address                                              |
| Pause, resume, delete, change interval      | Maintainer                                                                |
| Change name, address, topic, authentication | Admin; or a maintainer who can post in the current channel                |
| Move to another channel                     | The previous row, plus can post in the destination. Applies to admins too |
| Set or keep the company-network mark        | Admin, and permitted by the operator                                      |
| Remove the company-network mark             | Same as changing the address                                              |
| Export or import OPML                       | Admin                                                                     |
| Import each entry                           | Same as create, for the channel it resolves to                            |
| Choose who can add feeds                    | Admin                                                                     |
| Copy feed links                             | Any active user, including guests                                         |
| Reset feed links                            | The user, for their own links                                             |
| Replace an RSS bot                          | Create permission; deactivating the bot uses the existing bot permission  |

**Rules**

- A feed whose channel the requester cannot see gives `Invalid channel feed ID`, the same as a feed that does not exist.
- Users removed from `can_add_feeds_group` can still maintain existing feeds.
- One request that changes several fields must satisfy the requirement of every field, or none is applied.
- Every operation except resetting links requires `CHANNEL_FEEDS_ENABLED`. Creating, importing and copying links also require a plan that includes the feature.
