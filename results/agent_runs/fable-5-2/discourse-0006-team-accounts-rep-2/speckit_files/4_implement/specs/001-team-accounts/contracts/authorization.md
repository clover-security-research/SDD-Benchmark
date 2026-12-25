# Contract: Authorization rules

**Feature**: `001-team-accounts` | **Spec**: [../spec.md](../spec.md) | **Endpoints**: [http-api.md](./http-api.md)

This is the contract the Guardian methods, service policies and request specs implement. Each rule is evaluated on the server at the time of the action, from current database state. A rule that cannot be evaluated refuses.

## 1. Definitions

| Term | Definition |
|---|---|
| **Person** | the authenticated human account behind the request: the session token's own user, or the user of the API credential. Never the team account. |
| **Manager** of team T | Person has a `group_users` row on T's group with `owner = true` |
| **Writer** of team T | Person has a `group_users` row on T's group with `owner = false` |
| **Member** | Manager or Writer |
| **Staff** | site admin or moderator. Category group moderators are not staff. |
| **Good standing** | active; not suspended; not staged; `id > 0`; not an anonymous-mode shadow; not a team account; request is not an impersonated session; if the site's second-factor requirement applies to the Person, a second factor is configured |
| **May post** | Good standing and not silenced |
| **Attribution audience** of team T | current Managers of T, and Staff |
| **Switch-capable** | Manager of T in Good standing; T's account is active and not suspended; if T's account is a moderator, Person is Staff; request is a browser session that is neither impersonating nor already switched |

The feature setting must be on for every row in §2–§5 except where marked †.

## 2. Administration

| Action | Allowed for | Also required |
|---|---|---|
| Preview / convert | admin | preconditions in data-model §1; fresh acknowledgement |
| Revert † | admin | account is a team account |
| Recover † | admin | account is reverted and still has its placeholder address |
| List team accounts, view switch records † | admin | |
| Delete / merge / anonymise a team account; delete a team group | nobody | must revert first |
| Grant admin to a team account | nobody | |
| Grant moderation to a team account | admin | team group has no free joining and no email-domain membership |
| Enable free joining or email-domain membership on a team group | as for any group | refused if the team account is a moderator |

## 3. Team page

| Action | Allowed for |
|---|---|
| View Team tab (members, categories, review setting) | Members in Good standing; Staff |
| Change review setting or team categories | Managers in Good standing; Staff — categories limited to those the caller can see |
| View recent team posts with writers | Attribution audience; only posts the caller can see |
| View own held items | Members in Good standing (own items only) |
| Add/remove members and owners | unchanged group rules |

## 4. Acting as the team

All rows require: Person is a Member of T who May post; request is not switched and not impersonated.

| Action | Required in addition |
|---|---|
| Create topic as T | category ∈ T's team categories; regular topic (not a personal message); Person can see the category; within Person's per-person limits; T's account may create a topic there |
| Create reply as T | topic's category ∈ T's team categories; not a personal message; Person can see the topic; within per-person limits; T's account may reply there (including closed topics or restricted categories where T's account is allowed) |
| Edit post as T | `post.user_id` = T's account; Person can see the post; within per-person edit limit; T's account may edit it (time limit, locked). Team-category membership of the post's current location is **not** required |
| Edit title / category / tags as T | topic's first post is authored by T's account; rules of "Edit post"; for a category change, Person can see the destination and the clamped guardian allows the move |

Capability clamp: for everything other than *where* the post may be placed, staff-only behaviour is available only if **both** T's account and the Person are staff. A non-staff Person never obtains whispers, warnings, bump control, unlisted creation, staff-only or hidden tags, staff exemptions from validation, watched-word or rate-limit exemptions, or any moderation action.

Not available through acting-as under any condition: personal messages; reading any content; deleting, flagging, liking, bookmarking; changing any setting; any endpoint other than the three in http-api §C.

Publication:

| Team review setting | Person's role now | Result |
|---|---|---|
| off | any Member | published (subject to the site's own approval rules) |
| on | Manager | published |
| on | Writer | held |

## 5. Team notifications

| Viewer | Sees |
|---|---|
| Switch-capable Manager of T | all of T's account's notifications |
| Other Member in Good standing | T's account's notifications that (a) have a topic, (b) are of a topic-content type on the fixed allowlist, and (c) the viewer can see as themselves (topic, post) — personal messages only if the viewer is personally a participant |
| Anyone else | nothing (`404`) |

Reading counts and marking read are limited to the same set. Marking read applies to T's account's notification.

Email to the team group's incoming address is sent only for allowlisted topic-content notifications about regular visible posts in non-message topics whose category is readable by everyone or by the team group. Never for account-security mail.

## 6. Switching and switched sessions

| Action | Allowed for |
|---|---|
| Switch into T | Switch-capable Person |
| Remain switched (checked on every request) | Switch-capable, ignoring the "not already switched" clause |
| Switch back † | any switched session, unconditionally |
| Create mobile app connection for T | switched session; scopes ⊆ {push, notifications, session_info} |
| Use a mobile app connection (checked on every request and before every push) | connection's manager is Switch-capable for T |

While switched, the session has T's account's own abilities, **except** that these are refused: setting a password; changing email; adding second factors, passkeys, security keys or linked logins; creating API credentials other than the app connection; MCP OAuth authorisation; calendar subscriptions; browser push subscription; deleting or anonymising the account; anonymous mode; switching again; acting as any team.

When a per-request check fails, the request is served as the Person (their own account), the switch is cleared and its record closed.

## 7. Attribution

| Viewer | `team_writer` on a team post / revision | `team_written_by_me` |
|---|---|---|
| Staff | yes | if theirs |
| Current Manager of the post's team | yes | if theirs |
| The writer (not a manager) | no | yes |
| Other Members of that team, members of other teams, ordinary members, anonymous | no | no |
| Admin-configured webhooks | yes | — |

After reversion there are no Managers of that team; only Staff see writers.

The answer does not depend on the team group's visibility or member-list settings.

## 8. Review queue

| Action on a held team item of team T | Allowed for |
|---|---|
| See in queue / counts | Staff; current Managers of T in Good standing |
| Approve | same; not available for a stale edit or a reverted team |
| Reject | same |
| Edit payload / delete | nobody |
| See own item's status and own text | its writer, while a Member of T |

Category group moderators have no access to these types.

## 9. Direct access to a team account

| Path | Result |
|---|---|
| Any sign-in, reset, activation or one-time-password flow | refused as "unknown account"; no email |
| Session creation for the account by any code path | raises |
| Admin API key acting as the account | refused |
| User API key owned by the account | refused unless a valid app connection |
| New credential of any kind for the account | refused, except the app connection |
| Admin impersonation | unchanged; cannot issue credentials; posts attributed to the admin |
| Incoming email claiming to be the account | rejected |

## 10. Required negative tests

Each line is at least one request spec asserting refusal with no state change:

1. Non-member posts with `as_team_account_id`.
2. Writer removed from the group between page load and submit.
3. Member posts as the team outside team categories; in a personal message; with `archetype=private_message`.
4. Member posts as the team in a topic they cannot see — response identical to a missing topic.
5. Member edits, as the team, a post not authored by the team (moderator team account).
6. Member edits, as the team, a team post in a personal message they are not part of.
7. Non-staff member of a moderator team sends each staff-only option (whisper, warning, no-bump, unlisted, staff tag, API-only fields).
8. Silenced / suspended / second-factor-missing member acts as the team.
9. Writer, non-member, and non-staff manager of a moderator team attempt to switch.
10. Switched manager demoted, suspended, deactivated, or has sessions revoked — next request is served as themselves or signed out.
11. Switched session attempts each action in §6's refusal list.
12. Switch back cannot name or reach any other account.
13. Team account as member of another team's group: no acting-as, no switch.
14. Every sign-in method against a converted account; assert no email job enqueued.
15. Admin API key with `Api-Username` of a team account; revoked/unknown user API key of a team account.
16. Non-audience viewers (anonymous, ordinary member, other team's writer, same team's writer for someone else's post) see no writer in post JSON, topic JSON, revision JSON, search results, user activity, RSS, notification payloads, MessageBus payloads, email.
17. Writer requests the review queue or approves a held item (including their own).
18. Category group moderator requests a held team item.
19. Non-member requests team notifications, totals, or mark-read; writer marks a notification they cannot see.
20. Writer does not see a personal-message notification of the team in list or totals.
21. Moderator, manager attempt convert / revert / recover.
22. Delete, merge, anonymise a team account; delete its group; enable open enrolment on a moderator team's group; grant admin.
23. Incoming mail from the team account's address and the site's own notification mail arriving at the group address create nothing.
24. Feature turned off: acting-as and switching refused; direct sign-in still refused.
