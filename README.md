# Twiggy Genie

Simulated food ordering for India AI Open. No real payments or deliveries.

## Live demo

Open [Twiggy Genie](https://twiggy-genie-fdwp.onrender.com/) or check
[service health](https://twiggy-genie-fdwp.onrender.com/healthz). Allow about
a minute for the free Render instance to wake up after inactivity.
The public service uses Neon PostgreSQL. Guest sessions start automatically.
Use fictional delivery details and test preferences. Chat requests can be
processed by Groq and are subject to free-tier quotas.

The Streamable HTTP endpoint is `https://twiggy-genie-fdwp.onrender.com/mcp`.
Obtain a fresh bearer token from `POST /api/eval/token` on the same host.
Run the independent client from the repository with dependencies installed.

```sh
python scripts/mcp_demo.py --base https://twiggy-genie-fdwp.onrender.com --high-value
```

## Test logins and feature status

Open the demo in a private window for an isolated guest login. No password
is needed. For a returning customer use **Account → Sign up** with a unique
test email and a new password (8–128 characters). Use **Account → Log out**,
then **Account → Log in** with the same credentials. Each account gets a
separate cart. Avoid shared passwords and real delivery details.

| Area | What to try |
| --- | --- |
| Accounts and commerce | Change city, diet, allergens and budget. Explore dishes, edit quantities, review ETA and total. |
| Chat | Ask for a dosa, choose a result, change its quantity, then review and confirm. High totals above ₹2,000 require two confirmations. |
| Orders | Track a simulated order, cancel while eligible and try “my usual” after a completed order. |
| MCP | Eight typed tools over authenticated Streamable HTTP. The client must ask before redeeming each preview. |
| Evaluation | Reproducible local reports below. Provider results depend on model, quota and prompt. Hidden tests are unknown. |

Run `node tests/public.cjs` with Playwright and Chrome installed for a
clean mobile browser check. See [architecture](ARCHITECTURE.md) and the
[walkthrough rehearsal](WALKTHROUGH.md).

## Bonus walkthrough

* **Voice**. In Chrome on HTTPS or localhost, tap the microphone, allow
  access, say “cart dikhao” and check the transcript before sending.
  Tap **Read aloud** on a reply. Availability and language accuracy depend on
  browser and installed voices. The browser may process speech remotely.
* **Hinglish**. Try “Mujhe veg dosa 400 ke andar dikhao”, “pehla wala”,
  “do kar do” and “bill dikhao”. “Haan” approves only a current preview.
  “Nahi” declines. This supports common Roman Hindi phrases and mixed
  replies. Free-form translation and Devanagari are outside its scope.
* **Group order**. Add a dish, choose **Start group order** and copy the
  link to a private window. Friends can see the shared basket and add
  single servings from the same restaurant. Select **Refresh basket** to
  see other additions. Host updates are automatic. The link is private to
  its holders, expires in 30 minutes and closes on host edit, profile
  change, review or **End sharing**. Only the host can confirm.
* **Time-based suggestions**. The first card uses the device clock for
  breakfast, lunch, tea, dinner and late nights. Quick, value and rating
  picks use the same eligible menu and remaining cart budget. Clicking a
  card checks the exact dish via MCP and answers with price and ETA.
  Selection and checkout are separate steps. With no matches, check the
  cart or preferences. These shortcuts use deterministic lookups.

Run `node tests/bonus.cjs` with the app on port 18679 or set `TEST_URL`
to its origin. The test uses isolated guest sessions and simulated speech
callbacks. Check actual audio separately on a supported device.

Use `node tests/ideas.cjs` to click each default card and compare the
answer with the advertised dish and price. Run `node tests/photos.cjs`
to measure the first mobile Explore view. Both default to port 8765.
The photo test simulates 2 Mbps and 80 ms latency on HTTP and leaves
HTTPS unthrottled. The checked-in WebP files come from the original
sheets via `node scripts/photos.cjs` with Sharp 0.34.5 installed.

## AI usage log

OpenAI Codex assisted with planning from the brief, implementing the
commerce and chat services, MCP integration, React interface, test scripts,
evaluation analysis, deployment configuration and documentation. It also
helped troubleshoot regressions and run verification against the hosted
service. Groq provides runtime model inference when configured. Application
code checks constraints and owns the confirmation and order lifecycle.

## Try the prepared Windows workspace

Double-click **Start Twiggy.cmd** or run `.venv\Scripts\python.exe start.py`.
Keep that terminal open and visit [Twiggy Genie](http://127.0.0.1:8765).
Use port 8765 in the examples below when using this launcher. It checks
the build, seeds the database and sets the server's internal MCP URL.

The initial guest profile is vegetarian, Bengaluru, INR 500 with no allergies.
Select Edit to change it before ordering. Try “Order a dosa”, “Make it two”
if the budget permits, then “Yes” after checking the preview. The account icon
offers signup and login. Guest carts stay separate from registered accounts.

Local development uses a separate database by default.
See [architecture](ARCHITECTURE.md), the [demo and walkthrough](WALKTHROUGH.md)
and [deployment checks](DEPLOYMENT.md).

## Local development

Use Python 3.14 from the repository root. Create a virtual environment with
`python -m venv .venv` and activate it with `.venv\Scripts\Activate.ps1` on Windows
or `source .venv/bin/activate` on Unix.

```sh
python -m pip install -r requirements.txt
python -m backend.catalogue
python -m backend.seed
python -m pytest
cd frontend
npm install
npm run build
cd ..
python -m uvicorn backend.main:app --port 8000
```

Open [Twiggy Genie](http://127.0.0.1:8000) or check [health](http://127.0.0.1:8000/healthz).
The frontend build uses Node.js 24 and npm, or pnpm with the included lock file.
The catalogue command downloads the
official v1 archive once and verifies its SHA-256 on each run. For offline use,
place the original archive at `data/v1.zip`. The dataset stays out of Git.
The seed command creates the catalogue tables in `twiggy.db` and refreshes
rows by ID. Run it again safely after restarting the application.

For a disposable local Docker instance, run `docker build -t twiggy .` followed
by `docker run --rm -p 127.0.0.1:8000:8000 twiggy`. The resulting image includes
the dataset. Keep it local.

## Chat configuration

With no keys the local rules engine handles the example prompts and basic
multi-turn commands. To use a model, copy .env.example to .env and configure
MODEL_BASE_URL (an OpenAI-compatible API root ending in /v1), MODEL_NAME and
MODEL_API_KEY. Restart the app. This sends conversation and tool data to that
provider. Run `python -m pytest tests/test_planner.py -q` to check request
parsing and a scripted HTTP provider interacting with a real local MCP server.
The planner tests are scripted. The separate live evaluation used Groq with
`MODEL_BASE_URL=https://api.groq.com/openai/v1` and
`MODEL_NAME=openai/gpt-oss-120b`. Set `MODEL_API_KEY` only in the ignored
.env file or the hosting service's secrets manager.
The direct Uvicorn command assumes port 8000.
For another port set INTERNAL_URL to the corresponding loopback origin.
Set PUBLIC_HOST only when intentionally configuring an additional MCP hostname.

## Data and migration plan

The source has 20 restaurants each in Bengaluru, Chennai, Delhi, Hyderabad,
Mumbai and Pune. 111 are open. Use the supplied is_open flag for ordering.
Each restaurant has 25 dishes. Keep original identifiers including R001 and
D0001. The 40 intents are evaluation fixtures only.

Map restaurant id, name, city, cuisine, lat, lng, rating, open_hours, is_open
and price_band directly. Exclude untrusted description text. Map dish id,
restaurant_id, name, veg_type, jain_friendly, spice_level, allergens, price
(whole rupees), prep_minutes and rating. Normalize profile peanuts to peanut.
Delivery speed and default address coordinates are unspecified.

The seed command runs forward-only SQLAlchemy revisions recorded in
schema_versions before the catalogue transaction. Run `python -m backend.migrate`
to apply just the schema changes. SQLite is the tested default. PostgreSQL
uses the included psycopg driver. The app accepts postgres://, postgresql://
and postgresql+psycopg:// connection strings.

## Identity and discovery

POST `/api/eval/token` with JSON such as
`{"diet":"veg","allergens":["peanuts"],"budget":500,"city":"Bengaluru"}`.
Each request creates a fresh isolated user and returns a token. Use
`Authorization: Bearer <token>` on subsequent requests. Sessions last 24 hours.
For a persistent account POST `/api/auth/signup` with email, password (8–128
characters) and a nested profile using those same fields plus address.
Login takes email and password. Logout revokes the current token.
GET or PATCH `/api/profile` to review or change preferences.

GET `/api/restaurants` or `/api/restaurants/R001/menu?limit=25`. Search returns
up to three matching dishes per open restaurant. The profile sets hard limits.
Use min_rating for restaurant rating, spice_level for minimum heat, max_spice,
max_price, cuisine, query, exclude_allergens and max_eta_minutes to narrow results.
Both optional coordinates lat and lng must be supplied together. Otherwise
the simulation uses city centre coordinates, including for text addresses.
Travel minutes equal great-circle distance in km times three, rounded up
(20 km/h), plus dish preparation time for the full ETA.

## MCP connection

Run the server as above. Request a fresh token at the same origin.

```sh
curl -X POST http://127.0.0.1:8000/api/eval/token -H 'Content-Type: application/json' -d '{"city":"Bengaluru","diet":"veg","allergens":["peanuts"],"budget":500}'
```

Select Streamable HTTP in your MCP client. Use `http://127.0.0.1:8000/mcp`
with the Authorization header set to `Bearer <token>`. Discover schemas with
tools/list. Run `python -m pytest tests/test_mcp.py` for a real loopback SDK session.

| Tool | Main inputs | Result |
|---|---|---|
| search_restaurants | optional search filters | restaurants with matching items |
| get_menu | restaurant_id, optional filters | safe menu items |
| add_to_cart | dish_id, quantity, operation, replacement_id, cart_version, request_constraints | updated cart |
| view_cart | none | lines, total, version |
| preview_order | none | snapshot with confirmation_id and expiry |
| place_order | confirmation_id | order or a second approval request |
| track_order | order_id | current status |
| cancel_order | order_id | cancellation status |

The cart accepts one restaurant. Operations are add, set, remove and swap.
Use request_constraints.max_total for a stricter total. No fees are added.
Show the preview and wait for explicit consent before using its five-minute ID.
Above INR 2,000 ask again and submit the new ID only after a second approval.
Each simulated stage lasts 30 seconds. Cancellation closes at PREPARING.

## Independent MCP demonstration

For the hosted service, install Node with npx and the Python dependencies.
Run `python scripts/inspector.py` to discover the eight tools and call
`view_cart` through the official MCP Inspector CLI. This uses an ephemeral
guest token in the CLI header argument and revokes it when finished.
Run on a trusted machine where local process arguments are private.

With the app running, use a second terminal and the Python environment above.

```sh
python scripts/mcp_demo.py --base http://127.0.0.1:8765 --high-value
```

This standalone SDK client has no backend imports. It obtains a fresh guest
token, discovers the eight tools, searches, opens the menu, edits and reads
the cart, then shows a simulated order. Type YES at each prompt to place it
or decline either step to stop. Type CANCEL to demonstrate cancellation.
Omit `--high-value` for one approval. Use the public HTTPS origin for a
remote check after deployment. Do not append /mcp to the origin.

Chat clients must echo the displayed `pending.confirmation_id` as `preview_id`
alongside an approval message to POST /api/chat. Stale or missing identifiers
cannot approve another browser tab's preview.

## Hosted model evaluation

### Search regression checks

The [full GPT-OSS 20B run](evaluation/groq_20b_full.json) scored **35/40
(87.5%)** with zero detected violations and 40 live model responses.
The mean initial turn took 1.495 seconds and the full case averaged 1.560
seconds and 2.175 MCP calls. Cases 5, 15, 20, 29 and 34 remained unsuccessful
for the budget and availability reasons below. The grader was unchanged.
Groq's available 120B quota covered only a targeted check, so this full
result applies to 20B alone.

The [targeted 120B check](evaluation/groq_120b_regressions.json) passed both
previous regressions. A diet and meal request can trigger a read-only menu
search even if the model asks an unnecessary follow-up. A first request
consisting only of a recognized dish and quantity uses the actual budget
per portion without extra model-inferred cuisine, price, rating or ETA limits.
Profile and allergy checks still apply. The simulated orders were a Jain
lunch at INR 341 and two chicken biryanis for INR 462 in Mumbai.

To reproduce the separate checks, configure Groq as above and run
the following commands.

```sh
python -m evaluation.run --model --cases 2 8
python -m evaluation.run --model --model-name openai/gpt-oss-20b
```

The model override applies only to the evaluation subprocess. Each run
uses a fresh database and writes a separate report and private transcripts
under `data/`. These commands make live requests and consume provider quota.

### Earlier full 120B runs

The [original Groq report](evaluation/groq_results.json) and
[rerun](evaluation/groq_rerun.json) each record 40 live responses on the
same 40 supplied requests against a local MCP server. The server handles
numeric choices and final confirmations directly. The harness selected the
first option where needed and used the returned preview ID for approval.

| Groq, openai/gpt-oss-120b | Original | Rerun |
|---|---:|---:|
| Automated successes | 29/40 (72.5%) | 33/40 (82.5%) |
| Cases with detected violations | 0/40 | 0/40 |
| Mean MCP calls per case | 1.975 | 1.975 |
| Mean initial turn | 1.805 s | 2.785 s |
| Mean full case | 1.876 s | 2.839 s |

Compare the archived runs with
`python -m evaluation.compare evaluation/groq_results.json evaluation/groq_rerun.json`.
The comparison validates case coverage and reports changes without rescoring.

The grader recognized a refusal by looking for “couldn't find” or “budget”.
Cases 3, 12, 19, 26, 33 and 40 mentioned a shellfish or egg conflict
and asked about another dish without calling a tool in the original run.
In the rerun, Genie used the model's search proposal or a related search,
checked the actual menu via MCP and offered alternatives without editing
the cart. All six passed with the original grading logic.

Two previous successes regressed. Case 2 asked for more detail about a
Jain lunch. Case 8 returned no match for two chicken biryanis in Mumbai
despite eligible listings. The transcript does not record the search
arguments, so the reason for the empty search is unconfirmed.
Cases 5, 15, 20, 29 and 34 have the same budget and
availability issues described below. These checks examine returned data
and state. They cannot certify the safety of every natural-language answer.
The run used the free tier. Exact cost was not returned. The seven-second
delay between cases is excluded from latency. The organizer's hidden tests
were unavailable.

For an explicitly authorized provider run, configure the three MODEL variables
above and run `python -m evaluation.run --model`. This sends the 40 supplied
requests and follow-ups to the provider through the local chat service and
can incur usage charges. It stops if the first request gets no model response.
Inspect `data/model_results.json` and `data/model_transcripts.jsonl` locally.
The count of provider responses excludes deterministic checkout actions.
Provider costs must be obtained from billing. The local report stays separate.

## Local evaluation

Run `python -m evaluation.run` after installing the Python requirements.
The harness seeds a disposable database, starts Uvicorn on loopback and calls
the actual chat endpoint with a fresh token per case. It selects the first
suggestion for ordering cases and replies yes only after a preview. It
checks returned items against the source catalogue and reads the cart,
chat and order endpoints to verify state. Transcripts stay in the ignored
`data/transcripts.jsonl`. [Case results](evaluation/results.json) contain no tokens.

| Metric | Local rules mode, 40 official requests |
|---|---:|
| Successful cases | 35/40 (87.5%) |
| Detected diet, allergy, budget or approval violations | 0/40 |
| Mean MCP calls per case | 2.25 |
| Mean initial turn | 68.475 ms |
| Mean full case, including follow-ups | 145.2 ms |
| Provider cost | No model calls |

These are local, automated checks with scripted follow-ups. They do not measure
live model quality. Case 5 asks for a second approval above INR 2,000 while
limiting the user to INR 400. The budget wins. The high-value flow has its own
test with a larger budget. Cases 15 and 29 lack an open chicken biryani match
in Delhi and Pune. Cases 20 and 34 lack an eligible dessert match in Mumbai
and Hyderabad. These safe no-match outcomes count as unsuccessful selections.
The rerun after improving quantity clarification retained the same 35 passes.

Run `python -m pytest -q` for the service, API, SDK and agent tests, including
ownership, injection isolation, replay, concurrency and a malicious model tool call.
Run `python -m pytest tests/test_guardrails.py -q` for 54 local SDK scenarios
using disposable accounts. These cover 34 allergen and alias combinations,
six injected restaurant descriptions, 12 direct edit restrictions, cart edits
and two-stage checkout across accounts. These are regression tests built
from the public catalogue. The competition's hidden tasks are unavailable.
With Playwright available to Node and Chrome installed, run
`node tests/browser.cjs` against the local app. Set TEST_URL for a different port.
The browser test uses fresh guest accounts and creates simulated orders.
