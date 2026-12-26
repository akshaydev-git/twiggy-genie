# Twiggy Genie walkthrough

## Opening in your own words

“Twiggy Genie helps someone order a meal in a simulated marketplace.
Suppose I have ₹500, eat vegetarian food and avoid peanuts. I want to ask
for lunch, change my mind about quantity and know what I’m agreeing to.
I’ll show you how the chat and an external MCP client both reach the same
checkout checks, including what happens when a request is unsafe.”

## A 20-minute rehearsal

| Minutes | Show | Explain aloud |
| --- | --- | --- |
| 0–2 | [Live app](https://twiggy-genie-fdwp.onrender.com/) in a private window | Start with the opening. Show the account and set the example profile. |
| 2–5 | Home, then free-form chat | Tap a dish, read price and ETA and show the empty cart. Then type a different request. Explain why these paths differ. |
| 5–8 | [Chat routing](backend/chat.py) and [planner](backend/planner.py) | Trace a new request, “first”, and “make it two”. Show how the model’s tool list changes. |
| 8–11 | [Commerce](backend/commerce.py) and [identity](backend/identity.py) | Walk through one failed edit and a successful preview. Explain owner isolation, expiry, single use and the second approval. |
| 11–14 | [Inspector](scripts/inspector.py), [SDK demo](scripts/mcp_demo.py) and [MCP tools](backend/protocol.py) | Discover the tools. Run the high-value example. Decline the second approval and explain why no order exists. |
| 14–17 | [Guardrails](tests/test_guardrails.py) and [reports](evaluation/) | Describe one failure, the fix, the measurement and one remaining limitation. |
| 17–19 | [Group links](backend/groups.py), [meal ideas](backend/ideas.py), [photos](frontend/dishes.jsx) | Explain an invitation race, a shortcut that saves a model call and the mobile performance trade-off. |
| 19–20 | [Architecture](ARCHITECTURE.md) | Summarize free-tier limits and the next production improvement. Take questions throughout. |

Before starting, open the live link early to allow for a cold start. Keep
the code files above open. From the repository root with dependencies
installed, use a second terminal for these commands. The Inspector check
needs Node with npx. Show the results, keeping credentials off screen.

```sh
python scripts/inspector.py
python scripts/mcp_demo.py --base https://twiggy-genie-fdwp.onrender.com --high-value
python -m pytest -q tests/test_guardrails.py tests/test_ideas.py
```

## The three questions to practise first

**Why is the confirmation ID in code?**

“A model can say yes by mistake. Only the service can issue and redeem
the random ID. In `transact`, a five-minute preview is tied to the user,
profile version and cart snapshot. Chat checks the ID the user saw.
The server checks again under a lock. Changing quantity clears the quote.
Above ₹2,000, the first approval returns another ID. Reusing the first
one fails. An external MCP client has to ask its own user for consent.”

**When does Genie ask, and when does it act?**

“An open-ended request needs clarification. A clear food search is
read-only. During model discovery only search is exposed. A home card
already identifies a dish, so the server rechecks eligibility and calls
get_menu directly. ‘First’ selects from stored choices. If a quantity
edit could refer to several items, Genie asks which one. Every edit goes
through the cart checks. A preview still needs explicit approval.”

**Describe one evaluation failure and what you changed.**

“In the first 120B run, six allergy-conflict cases stopped after a warning.
The assistant hadn’t checked what else the user could eat. I added a
bounded search for related options and filtered them against the actual
menu. Those six passed, but two other cases regressed. That explains
29 to 33, a net improvement of four. I then fixed the Jain lunch and
Mumbai biryani cases. Both passed a targeted rerun. The 35 out of 40
full model result is for 20B. I haven’t established that score on 120B.”

Open [the original report](evaluation/groq_results.json), [the rerun](evaluation/groq_rerun.json),
[the targeted check](evaluation/groq_120b_regressions.json) and
[the full 20B run](evaluation/groq_20b_full.json). These are recorded
runs against a local app with hosted inference. They predate the latest
home cards. The hidden task results are unknown.

## Follow-up drills

* **Can your friend order for you?** A 30-minute link permits reading
  shared lines and adding single servings. The server stores a digest.
  Both profiles filter additions. The host’s budget applies. A concurrent
  approval and addition serialize on the host row. Reviewing closes the link.
* **Why did a safe response lose points?** Case 5 requested a high-value
  flow with a ₹400 budget. The budget check wins. Demonstrate the second
  approval separately with a ₹5,000 budget.
* **What makes the app faster?** A 390-pixel Chrome benchmark at 2 Mbps
  and 80 ms latency fetched 54,670 bytes for three nearby dish photos,
  down from 3,671,574 bytes for six sheets. This measures photo traffic,
  not the entire app. Repeat with `node tests/photos.cjs`.
* **What happens if Groq is unavailable?** Explore and menu-backed cards
  work without inference. The configured model path can report a quota
  error. Local rules mode is a separate configuration.
* **What would you scale first?** Shared rate limits and chat coordination
  before adding workers. Order ownership and cart transactions already
  live in PostgreSQL. Simulated delivery uses elapsed time.
* **How did you use AI?** Describe the assistance recorded in the
  [README](README.md), then demonstrate one check you understand. Be
  precise about what you personally wrote, reviewed and tested.

## Five-minute demonstration

1. **Start with the user.** Open a fresh guest session, select Bengaluru,
   vegetarian, INR 500 and peanut allergy. Ask “Something nice”. Show the
   clarifying question. Explain that the assistant has no payment access.
2. **Show a real decision.** Ask “Find vegetarian dosa in Bengaluru below
   500”. Choose an option above INR 250 if available. Ask “Make it two”.
   The service should reject the over-budget change and preserve the
   original line. If the dish is cheaper, ask for a quantity whose total
   exceeds INR 500. Show the tool trace and the cart.
3. **Show consent.** Ask for a fresh preview. Read the serving count,
   address, total and ETA. Show that Orders is still empty. Confirm once.
   Watch the status in chat and open Orders. Try Show my usual, then cancel
   before preparation if still eligible. The suggestion alone cannot buy food.
4. **Switch clients.** Run the hosted SDK command above in a
   second terminal. The client creates its own guest, lists the eight tools,
   selects six INR 343 dosas and shows INR 2,058. Approve once and decline
   the second prompt. Repeat with two approvals to show tracking. Each run
   uses a new account. Use `--base` for a different server origin.
5. **Show evidence.** The latest full hosted run scored 35/40 on GPT-OSS
   20B. On 120B, the previous full run scored 33/40 and both regression
   cases passed after the fix in a separate two-case check. Explain why
   that check cannot establish a new full score for 120B. The local rules
   baseline also scored 35/40 independently.
   Show one of the 54 SDK regression cases in tests/test_guardrails.py.
   State which components ran locally and which ran on a provider.

## Rehearsal questions

**Where does the model stop?** The app acts as the MCP host. Its client
discovers tools and sends authenticated requests to the server over
Streamable HTTP. The model proposes tool arguments. Food facts, cart
mutations and prices come from the server. The model cannot call placement
or cancellation. Exact approval text must accompany the displayed preview ID.

**Why can’t an old tab approve a new cart?** A five-minute quote is bound
to its owner, profile version and cart snapshot including address and prices.
A cart edit invalidates the quote. The checkout transaction locks the user
row, validates the quote and either rotates its ID for a second approval
or records an order and clears the cart. Replays fail. A separate MCP host
must collect consent itself.

**How do you deal with misleading menu text?** The seeder projects selected
fields and discards descriptions. Search and checkout both enforce typed
diet and allergen data. The regression suite includes six injected restaurants.
Declared metadata cannot establish real-world kitchen safety.

**How is ETA computed?** Haversine distance from the profile coordinates or
city centre is multiplied by three minutes per kilometre and rounded up.
Use the longest preparation time plus travel for the cart. The simulated
order advances every 30 seconds independently of that estimate.

**What did a live test uncover?** An empty search in the first provider
probe led to six search calls. Ordinary discovery now stops after one search.
A named allergen conflict can trigger up to three searches for alternatives.
The 40-case report counts 40
initial model responses. The model can still make additional calls on edits.

**What would you improve?** Judge refusals semantically against a reviewed
rubric, measure provider usage, and check concurrency on hosted PostgreSQL.
The local tests are evidence for specific behaviours only.

## Practice

Try the demo without reading this page. Explain one rejected tool call using
the input, the server decision and the resulting cart. Then explain how
six new passes produced a net gain of four. Keep API keys, raw tokens and private
transcripts off screen.
