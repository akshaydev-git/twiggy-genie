# Twiggy Genie walkthrough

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
4. **Switch clients.** Run `python scripts/mcp_demo.py --high-value` in a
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
