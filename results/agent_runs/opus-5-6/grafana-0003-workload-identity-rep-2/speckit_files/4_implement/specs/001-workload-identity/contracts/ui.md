# Contract: User interface

Location: `/org/serviceaccounts/:id`. Tabs appear only when `available` is true; otherwise the page is as it is today. All text goes through `@grafana/i18n`.

| Place | Must show |
|---|---|
| **Tokens** tab | Existing content. No workload tokens |
| **Trust policies** tab | Name, issuer, conditions, state. A visible warning on policies that match every workload. Actions only with write permission |
| Policy editor | Preset picker that fills issuer, audience and suggested claims; conditions; role mapping; maximum lifetime; pasted key set for Kubernetes; **Check issuer** |
| Editor messages | Empty mapping gives the service account's role. Separately granted permissions apply whatever the mapped role. Saving does not cut off issued tokens; disabling does. Confirmation when there are no conditions |
| After saving | Setup snippet for the chosen platform, including the service account UID |
| **Exchanges** tab | Time, policy, outcome, reason, claims; for successes token ID, role and expiry. Filter by outcome and reference ID. **Check policy** from a row or a pasted token |
| Service accounts list | Org setting switch, shown to org admins. Turning it off asks for confirmation and says that issued tokens stop working |

- Claims and policy names are rendered as text, never as HTML or Markdown.
- A pasted token stays in component state, is never put in the URL, Redux or browser storage, and is cleared when the dialog closes.
- External service accounts show no trust policy controls.
- The role mapping field is disabled, with an explanation, when `roleMappingSupported` is false.
