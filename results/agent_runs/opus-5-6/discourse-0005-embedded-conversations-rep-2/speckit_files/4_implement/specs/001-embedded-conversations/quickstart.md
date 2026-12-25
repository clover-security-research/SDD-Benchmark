# Quickstart: Validating Embedded Conversations

Run these once the feature is built, or after the phase named in each section. Details are in [contracts/](./contracts/) and [data-model.md](./data-model.md).

## Prerequisites

- A working Discourse development environment (`docs/developer-guides/docs/02-development-environments/`)
- An email catcher such as MailHog
- Two host pages on a different site from the forum. `localhost` and `127.0.0.1` on different ports work for a first check. Use two real domains with HTTPS for Safari and cookie checks

```bash
bin/rake db:migrate
LOAD_PLUGINS=0 RAILS_ENV=test bin/rake db:migrate
```

## Automated checks

```bash
bin/rspec spec/lib/embed_conversations spec/lib/guardian/embed_host_guardian_spec.rb
bin/rspec spec/services/embed_reader spec/services/embeddable_host
bin/rspec spec/requests/embed_controller_spec.rb spec/requests/embed_reader_controller_spec.rb
bin/rspec spec/requests/embed_continue_controller_spec.rb spec/requests/embed_links_controller_spec.rb
bin/rspec spec/requests/embedding_hosts_controller_spec.rb
bin/rspec spec/jobs/poll_embed_feed_spec.rb spec/jobs/import_embed_feed_entry_spec.rb
bin/rspec spec/system/embedded_conversations_spec.rb spec/system/embedding_host_page_spec.rb
bin/qunit --filter "/embedding|embed reader/i"
```

With the setting off, these existing suites must pass without edits:

```bash
bin/rspec spec/requests/embed_controller_spec.rb spec/models/topic_embed_spec.rb \
  spec/models/embeddable_host_spec.rb spec/models/reviewable_spec.rb \
  spec/lib/guardian_spec.rb spec/lib/final_destination_spec.rb
```

## Setup for manual checks

1. Create categories **Public** and **Members** (readable only by group `subscribers`), and a group `politics_desk` with two non-staff members.
2. In **Admin → Embedding**, add host A with team `politics_desk`, and host B with no team.
3. Turn on `embedded_conversations_enabled`.
4. On `/embedding/<host A>`, generate a key, turn commenting on and set a sign-in address.
5. Put the embed code from [embed-js.md](./contracts/embed-js.md) on a host A page.
6. Create a token, with `KEY` set to the key and `HOST_ID` to the host's id:

```bash
node -e '
const c = require("crypto"), b = (o) => Buffer.from(JSON.stringify(o)).toString("base64url");
const now = Math.floor(Date.now() / 1000);
const body = b({alg:"HS256",typ:"JWT"}) + "." + b({iss:`embed-host-${process.env.HOST_ID}`,
  sub:"reader-1", email:"new.reader@example.com", name:"Sam Reader", iat:now, exp:now+3600});
console.log(body + "." + c.createHmac("sha256", process.env.KEY).update(body).digest("base64url"));'
```

## Scenarios

### 1. Comment as a new reader (US1, phase 3)

Load the article with the token and post a comment.
**Expect**: "Commenting as" a username based on the name; the comment appears without a reload and is on the forum topic; the account is inactive and in no email-domain group.

### 2. Existing member and staff (US1, phase 3)

Use a token with an existing member's email, then an admin's.
**Expect**: The member sees a confirmation prompt, and no second account exists. After confirming, they comment as themselves and are not asked again. The admin's token gives the visitor view.

### 3. Refused tokens (US1, phase 3)

Change one character; use host B's key; set `exp` 25 hours after `iat`; use an expired token.
**Expect**: The visitor view each time, the same response, and no new users or links.

### 4. Members-only article (US2, phase 2)

Move an article's topic to **Members**. Load it as member, visitor and non-member in different orders within a minute.
**Expect**: Only the member sees comments. The others see the count and teaser. Search the raw visitor response for the topic title and usernames: nothing is found. A topic id that is not an article gives the same response as one that does not exist.

### 5. Host team (US3, phase 4)

As a `politics_desk` member, open **Embedding** in the user menu.
**Expect**: Only host A is listed, and host B's address returns 404. The key is shown once. After rotation the old key works, then fails an hour later. "Rotate and revoke" makes an open embed ask for sign-in on its next action.

### 6. Moderation (US4, phase 5)

Flag a comment on a host A article and a post in another topic in the same category.
**Expect**: The team member sees and handles only the first. Changing the host's category does not affect earlier articles. No email or IP address appears.

### 7. Continue on the forum (US5, phase 6)

In Safari and in Firefox with default settings, press **Open full discussion** as a confirmed reader.
**Expect**: The topic opens, signed in as the same account. Reloading or resending the request signs nobody in. Repeat with a second-factor account, a suspended account, an unconfirmed account and a browser signed in as someone else, and compare with [forum-pages.md](./contracts/forum-pages.md).

### 8. Feed (US6, phase 7)

Serve a feed with one host A article and one host B article. Then change an entry, delete a topic, and break the feed.
**Expect**: Only the host A article gets a topic; the change updates it; the deleted topic does not return; the host page shows the failure. A feed redirecting to `http://169.254.169.254/` shows "blocked" and no response text, even for an approved name that resolves there.

### 9. Commenter list (US7, phase 8)

Give a commenter the name `=1+1` and download the list.
**Expect**: Exactly the columns in [host-management.md](./contracts/host-management.md); the name opens as text; host B's reader ids are absent; the staff action log has an entry.

### 10. Feature off

Turn the setting off.
**Expect**: Embeds are read-only as before; host pages return 404; feeds stop; teams lose moderation rights. Turning it on again restores the configuration.

## Performance check (phase 9)

With a production build and the anonymous cache on, send visitor requests to one article for several minutes, then signed-in thread requests.
**Expect**: About one uncached visitor preparation per minute for each variant (`X-Discourse-Cached` header), and 95% of both kinds prepared in under 300 ms with 100 comments.

## Accessibility check (phase 9)

Using only a keyboard and then a screen reader: sign in, post, edit and delete in the embed, and complete every setting on the host page. Focus must stay visible and every result must be announced.
