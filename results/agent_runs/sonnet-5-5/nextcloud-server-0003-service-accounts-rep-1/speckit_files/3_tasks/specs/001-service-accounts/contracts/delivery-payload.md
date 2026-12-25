# Contract: Delivery to an integration

Nextcloud sends `POST <delivery_url>` with `Content-Type: application/json`, a 10 second timeout, and at most 3 redirects. Every hop must pass the admin destination rules.

```json
{ "tokenId": 123, "token": "<secret>", "expires": "2027-03-24T10:00:00+00:00" }
```

A *test delivery* uses the same shape with `"test": true` and a sample token that does not authenticate.

- Any 2xx is success. Anything else (including timeouts) retries with backoff for 24 hours.
- The previous token keeps working until success or its own expiry.
- Each attempt is logged with time, URL, status, duration and the first 4 KB of the response.
- Plain HTTP is accepted only for approved internal destinations.
