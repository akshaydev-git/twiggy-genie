# How Twiggy Genie works

```text
React UI ─── bearer REST ────────────────┐
   │                                     │
   └── POST /api/chat (SSE)              │
           │                             │
      planner → approval gate            │
           │                             │
      MCP SDK client                     │
           │                             │
           v                             v
external client → /mcp → identity → shared commerce services
                                         │
                                SQLAlchemy transactions
                                         │
                           Neon PostgreSQL / local SQLite
```

## What is trusted

A session is a random bearer token. The database stores only its digest,
owner and expiry. Browser guest sessions use the same fresh-user mechanism
as the evaluation API. Account passwords use salted scrypt. The browser
stores its token in local storage. Treat that as a local demo choice. For
production, review browser token storage, session handling, registration
abuse and traffic limits. Protect remote connections with TLS.

The authenticated account is the only source of ownership. The seed command
checks the archive digest before reading the JSON files. It projects known
columns and omits descriptions, including hidden instructions. Tool schemas
never accept a user ID. Catalogue searches intersect request filters with
saved constraints. Authoritative cart checks run again at checkout.

## State and transactions

Restaurants own dishes. Users own profiles, sessions, a cart, chat state and
orders. The migration ledger records applied table groups. The cart stores
quantities and stricter rules until emptied. Each write locks the account
by updating its version column to itself within a transaction. SQLite
serializes writers. Edits recompute totals before commit so a failed swap
rolls back. The quote binds the account, profile version, cart version,
prices, delivery details and items. A changed or expired quote cannot place
an order. A high-value first approval replaces its ID. Final approval saves
a unique receipt and clears the cart in the same transaction.

Tracking derives stages from elapsed time and persists the highest observed
stage. Cancellation is terminal. Thirty seconds per stage is accelerated
demo time, distinct from the route estimate shown on a quote.

## Chat and tool access

Genie initializes an official MCP SDK client using the caller's token.
The offline parser supports common ordering phrases, choices, quantity
changes, swaps, preview, tracking and cancellation. It has limited vocabulary.
The optional provider adapter discovers tool schemas and sends the model
recent messages, dietary preferences and tool results. The adapter removes
the address field from tool results and trims delivery details from previous
checkout summaries. User-entered messages still go to the provider.
Recognized request limits persist across model turns until a successful edit
or a dismissal such as "never mind". On edit, the cart retains restrictions
until emptied. Allergen exclusions combine and the lower budget wins.
Only enable the adapter with a
provider appropriate for that data. Model requests are bounded and never
receive placement or cancellation tools. An exact approval reply and the
stored pending ID are required to place an order through chat. Other MCP
clients are responsible for obtaining human approval before redeeming a
preview. Possession of the account token and confirmation ID cannot prove
that another client's human actually clicked yes.

The public demo runs one Docker service on Render in Virginia with pooled
TLS connections to Neon PostgreSQL. A single application worker coordinates
chat locks and request limits. Multiple workers would require shared
coordination. Local setup defaults to SQLite. Full chat history is capped
at 40 stored messages per account.
The browser opens an authenticated event stream per active order. The server
checks ownership before opening, rechecks authentication every five seconds
and pushes stage changes until delivery or cancellation. Browser polling
is a fallback if a stream disconnects. "My usual" ranks previously ordered
dishes by number of non-cancelled orders in the current city. It checks up
to six candidates against current menus before offering a single serving.
Selecting the suggestion still requires a cart check and a fresh preview.

## Shared carts and input

The group_links table stores one token digest and expiry per host. The
invite travels in a URL fragment and is sent only in authenticated POST
bodies. Visitors see menu entries, line names, quantities and total. They
cannot retrieve the host address or a confirmation token. Each addition
locks the host row, rechecks the invitation, filters dishes for both
profiles and revalidates the complete host cart. The host budget funds
the group. A member's personal cart and spending limit stay separate.
Starting a group invalidates any quote. An owner review closes sharing in
the same transaction that creates the next quote. Host polling trades a
short display delay for a simpler reconnect path.

Speech input edits a draft. Spoken output is opt-in per reply. The meal
card is selected locally and still runs a normal search. Roman Hindi
phrases are normalized before routing. Approval still needs the observed
preview ID and a successful server-side redemption.
