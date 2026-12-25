# Deployment checklist

## Public deployment

[Twiggy Genie](https://twiggy-genie-fdwp.onrender.com/) is deployed from
commit `d819163` on Render Free with Neon Free PostgreSQL. Check
[health](https://twiggy-genie-fdwp.onrender.com/healthz) before a demo.

The public verification used synthetic accounts. Groq returned three
menu choices, the app streamed an order status, and a second account
could not read the order. The standalone MCP client discovered all eight
tools, placed a simulated INR 2,058 order with two separate approvals,
tracked it and cancelled it. The service rejected unauthenticated MCP access.
After a restart, a fresh login retrieved the saved profile and the same
INR 343 order with its original items and total.

An initial external client call timed out and one login attempt during
restart received a temporary 502. Wait for health to recover and review
cart and order state before retrying any write.

## Render Free with Neon Free

The [Render Blueprint](render.yaml) selects a free Docker web service in
Virginia, near the Neon database in AWS us-east-1. It does not create a Render database. Keep both accounts on free
plans and check workspace billing before creation. Render may bill for
overages if a payment method is present. Check [Render's free service
limitations](https://render.com/docs/free) and [Neon's plan limits](https://neon.com/pricing).
Allow for startup time after inactivity when demonstrating MCP.

1. Create a dedicated Neon Free project near the web service region. Use
   its PostgreSQL connection URI with TLS parameters intact. Keep the
   local SQLite database separate. The new database starts with the
   public catalogue and no local users or orders.
2. In Render, create a Blueprint from the main branch. Review that only
   one free web service is listed. Provide DATABASE_URL and MODEL_API_KEY
   through the secret fields. Never put these in render.yaml or Git.
   MODEL_NAME defaults to openai/gpt-oss-120b on Groq.
3. Render provides RENDER_EXTERNAL_HOSTNAME. The app uses that value
   to allow its MCP hostname and require PostgreSQL. For an additional
   custom domain set PUBLIC_HOST. The service limits authentication and
   guest creation to 30 requests per minute combined and model requests
   to 10 per minute across the single worker. These in-memory limits
   reset on restart. Provider quotas still apply.
4. New commits do not automatically rebuild the app. Deploy manually
   after checking tests and remaining build minutes. Run the checks below.

## Other Docker hosts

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
