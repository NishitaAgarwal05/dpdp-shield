# DPDP Shield UI

The Next.js UI proxies shield requests to the FastAPI service through
`/api/shield`.

## Run locally

```bash
npm ci
npm run dev
```

By default, the proxy targets `http://127.0.0.1:8000`. Set `DPDP_API_URL` to
override it. The variable is read on the server and is not exposed to browser
code.

## Render deployment

The UI is live at https://dpdp-shield-web.onrender.com as a Render Free Docker
web service. Its server-side `DPDP_API_URL` points to the FastAPI service's
HTTPS domain. Set `HOSTNAME=0.0.0.0` so Next.js binds to Render's network
interface. The service may sleep after 15 minutes without inbound traffic and
take about a minute to wake; it shares the Render workspace's free instance
hours with the API.

Use synthetic examples only. Do not submit real personal data.
