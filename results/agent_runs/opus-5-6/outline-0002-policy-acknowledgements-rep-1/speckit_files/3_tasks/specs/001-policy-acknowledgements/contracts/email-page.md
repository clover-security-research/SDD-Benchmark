# Contract: Email Page and Emails

## `GET /acknowledge?id=<recipientId>&token=<token>[&documentId=<id>]`

Server-rendered HTML in the recipient's language. Cookies and sessions are ignored. Never records a response.

| State | Status | Shows |
|---|---|---|
| Can confirm | 200 | "Confirming as **Ana Silva**", a warning that nobody else should confirm, message, due date, policy text, typed name field if required, **I've read and understood** |
| Already confirmed | 200 | "Thanks, Ana — your acknowledgement was recorded", date, policy text |
| Pack | 200 | As above for one document, plus the list of covered documents with progress and a link to the next |
| Anything else | 404 | "This link is no longer active", with no names, titles or policy text |

"Anything else" covers a bad ID or token, closed, withdrawn, feature off, suspended or deleted recipient, removed from the audience, needs access, and no available document. They look identical.

**Headers**: `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow`, `Cache-Control: no-store`. No third-party scripts. Private images use signed URLs valid for one hour.

**Accessibility**: one `h1`, a labelled input, a real `button`, errors linked with `aria-describedby`, usable at 320 px and without JavaScript.

## `POST /acknowledge`

Form fields: `id`, `token`, `documentId`, `versionId`, `typedName`.

- Success or already confirmed: 303 to the `GET` page
- Missing typed name: 422, the page again with the error and the same version
- Version not presented in this round: 409, the page with current text and a request to read it again
- Otherwise: the 404 page

**Limits**: 300 requests a minute per IP address and 30 a minute per recipient, then 429 with `Retry-After`.

## Emails

| Template | When | `beforeSend` cancels unless |
|---|---|---|
| `AcknowledgementRequestEmail` | First email, reminder, nudge (`kind` prop) | Request open, feature on, round still current, person active, outstanding, and able to open the policy |
| `AcknowledgementReceiptEmail` | After an email or in-person response | The response exists and the person has an email address |

- Subject: "Please confirm “{{ title }}” by {{ date }}"
- Contents: message, due date, excerpt of up to 600 characters (left out when `PreviewsInEmails` is off), **Open policy**, **Acknowledge**, and a line saying the link confirms only for the named person
- No unsubscribe link, since preferences do not apply (FR-043)
- Job props hold `recipientId`, never the link or token
- The receipt states the policy, time, method and recorder, and names the request's owner to contact
