# Deployment checklist

The local app and the Groq API path have been exercised. This repository
does not represent a verified public deployment. Docker and managed
PostgreSQL still require a host-side test.

## Single-service deployment

1. Connect the repository to a Docker-capable host. Use the root Dockerfile,
   a single replica and a single process. The build downloads the pinned
   catalogue and builds the SPA. Keep the resulting image private.
2. Provision persistent PostgreSQL and a private network or TLS connection.
   Set DATABASE_URL from the host's database secret. The app accepts
   postgres://, postgresql:// and postgresql+psycopg:// URLs. Preserve the
   provider's TLS options. Use a dedicated database and user.
3. Assign an HTTPS domain. Set PUBLIC_HOST to its hostname without a scheme,
   path or trailing slash. This also makes startup reject SQLite. The
   container derives INTERNAL_URL from PORT. Keep this loopback-only.
4. Configure MODEL_NAME, MODEL_BASE_URL and MODEL_API_KEY in server settings.
   Use a dedicated deployment key. Keep it out of Git, frontend bundles and
   logs. Set provider spending controls and protect anonymous token issuance
   and model routes with host-side rate limits before public access.
5. Use /healthz as the health check. Forward /api and /mcp on the same
   origin. Allow streaming, disable proxy buffering for event streams and
   allow at least 90 seconds for chat. Startup applies migrations and
   upserts catalogue rows. Back up the database before upgrading.

## Acceptance checks

- Verify /healthz and the SPA from outside the host. Check unauthorized
  /mcp access returns 401. Use a fresh guest and a separate registered
  account. Do not publish credentials.
- Run `python scripts/mcp_demo.py --base https://YOUR-HOST --high-value`
  from another machine. Test decline, two approvals, tracking and cancellation.
- Confirm an order with a test account. Restart the service and sign back
  in. Verify the same order and profile persist. Confirm another user cannot
  read the order. Check that logs contain neither tokens nor addresses.
- Test a live order stream, quota errors and explicit approval after a cart
  edit. Verify uptime and costs for the required judging period before
  submitting the public URL. Roll back to the previous image if checks fail,
  keeping the database and its backup intact.
