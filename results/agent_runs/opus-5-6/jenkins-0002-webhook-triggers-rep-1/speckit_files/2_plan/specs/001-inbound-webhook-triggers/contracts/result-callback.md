# Contract: Result Callback

One logical `POST` per delivery, after every build it started has completed.

```json
{
  "hook": "3f0c…",
  "delivery": "72d3162e-cc78-11e3-81ab-4c9367dc0958",
  "builds": [
    {"job": "team/payments-api", "number": 42, "result": "SUCCESS", "url": "https://jenkins.example/job/team/job/payments-api/42/"},
    {"job": "team/svc-ledger", "number": null, "result": "ABORTED", "url": null}
  ],
  "result": "ABORTED"
}
```

- `Content-Type: application/json; charset=utf-8`. No Jenkins or hook credential, and no signature.
- `number` and `url` are `null` for a build cancelled in the queue. `url` is also `null` if no Jenkins URL is configured.
- `result` is the worst build result by `hudson.model.Result` ordering. Jobs that did not start are not listed.
- **Address**: authenticated `callback_url` query parameter, else the `callback_url` mapping, else the hook's URL. An unapproved delivery-supplied address is not replaced.
- **Success**: any 2xx. **Retry**: 5xx, connection errors and timeouts, 3 times after 10, 30 and 90 s. Other responses are final.
- **Redirects**: 301, 302, 307, 308 re-send the POST, at most 5 hops, each checked again. 303 is not followed.
- **Prohibited addresses**: see [research R11](../research.md).
- After a controller crash during an attempt, the callback can arrive twice; use `delivery` to de-duplicate.
