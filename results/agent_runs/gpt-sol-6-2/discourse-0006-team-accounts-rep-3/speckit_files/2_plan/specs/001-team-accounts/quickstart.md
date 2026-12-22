# Team Accounts validation quickstart

Run after implementation on a disposable Discourse development site. Use the repository's Ruby, Node and pnpm versions, installed gems and packages, and running PostgreSQL and Redis. Use a test mailbox and the partner DiscourseHub build for device checks.

From the repository root:

```sh
bin/rake db:migrate
bin/dev
```

Enable Team Accounts in Admin settings, confirm the cap defaults to 10 and create a public posting category and a restricted category. Prepare an admin, a non-admin moderator to convert, a group owner, two non-owner members, an unrelated member and a visitor. Seed a moderator post, existing sign-in methods and devices, and configure a test incoming email for the group. Use separate browser profiles. Routes and expected interface semantics are in [the contracts](contracts/interfaces.md).

| Scenario | Steps | Expected result |
|---|---|---|
| Convert and verify credential revocation | Confirm conversion from the moderator's admin user page. Retry with each old credential and existing device. Disable the feature temporarily and retry direct login. Try duplicate conversion and exercise cap and email-conflict errors. | Original identity, history and moderator presentation survive. Direct credentials fail in both availability states. Invalid conversions leave account, group and credentials intact. |
| Publish and edit | As a writer, create a topic and reply as the team in scope. Try a restricted destination as an actor lacking access. Move the topic outside scope, edit a team post, then attempt another reply as the team. Remove the writer during a draft and submit. | Team receives public authorship and post credit. Existing permitted edits succeed with applicable team limits. New out-of-scope posts and removed-writer submissions fail. Reload reflects current membership. |
| Review and race | Enable review. Submit a writer topic and reply, a manager reply and a published-post edit. Open the queue as manager, staff and unrelated user. Race two approvals, reject the other item, and test approval after the category becomes ineligible. | Writer content stays private until approval. Exactly one post is committed with approval-time publication and original writer attribution. Rejection and ineligible approval publish nothing. Manager/edits go through ordinary rules. |
| Attribution and integrations | Compare raw responses, bylines, Team tab, revision history and webhook deliveries for a manager, writer, authorized staff, ordinary viewer and explicitly scoped integration. | Restricted attribution is absent from unauthorized responses and deliveries, including with a public roster. Team author stays public. |
| Switch and revoke | Switch as owner on web and Hub, read and answer a team PM, update team avatar/preferences, verify team push, and switch back. Switch again, downgrade the owner to writer and restore ownership. | Team settings and PMs belong to the team. Switch-back is always accessible in switched mode. Downgrade ends switched access and team-device delivery, leaves writer rights, and old grants stay invalid after restoration. |
| Shared notifications and scale | Enroll through the group's email-domain flow. Use a 140-member roster. Mark a visible team notification read as one writer and refresh as the other. Compare private-message counts, titles and excerpts between writer and manager. | Enrollment needs no second roster. Team read state is shared and personal state is independent. Private items and counts appear only with manager inbox access. |
| Reversion and metrics | Leave a review pending, revert with a new address and complete the password reset. Check staff/group history, former-group attribution and reports. | Pending review is closed, credentials are restored only through reset, historical attribution follows former-group permissions, and reports reflect publication, distinct writers, review adoption and approval latency. |

Exercise automated suites through `bin/rspec` and `bin/qunit`. Include targeted service and request coverage for rollback, concurrent approval, live membership, every auth path and serializer/event redaction. Use system or acceptance coverage for the admin, composer, group, review and notification flows. Record Hub evidence separately, and capture launch usability and post-launch survey/support results against SC-001–003.
