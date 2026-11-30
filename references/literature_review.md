# Preliminary literature map

This is a reading plan and a contribution check, not the essay's literature review. Publication details that are not taken from a document in hand are marked as still to verify. Nothing here is a result of our data.

## What the course already gives the paper

Set 1 places the essay under market design and regulation, with limit-order-book theory and empirical liquidity measurement on the examinable core.

Set 5 writes the measures the essay has to keep distinct:

- Duration-weighted quoted spread and percentage quoted spread, equations (1) and (2).
- Share-weighted effective spread, `2(P - M) ` times trade direction, equation (3).
- Share-weighted five-minute realized spread, equation (4).

Set 5 also covers Battalio, Holden, Pierson, Shim, and Wu (2026) on SIP look-ahead bias. That paper is a reason to be careful with any later TAQ effective spread. It is not a competing answer to the Rule 605 question. The same set covers Kwan, Philip, and Shkilko on which state variables make an order informative. Queue position, depth, and recent order history are in that set of variables. Rule 605 does not report them.

Set 6 is the dealer-market block, built on Glosten and Milgrom (1985). The economic point to carry into the essay is that a spread compensates for trading with better-informed counterparties. A realized spread is one empirical trace of post-trade price movement. It is not, by itself, the Glosten-Milgrom adverse-selection component.

The syllabus theory block for endogenous market-versus-limit choice is Parlour (1998), Foucault, Kadan, and Kandel (2005), Goettler, Parlour, and Rajan (2005, 2009), Bhattacharya and Saar (2021), and Riccò, Rindi, and Seppi. The local Riccò, Rindi, and Seppi file is the 23 May 2024 draft titled "Optimal Fee Pricing" (SSRN 3779195). The syllabus dates that paper 2023. The title, date, and publication status need one citation check before the essay. The paper is about fee breakdown and tick size. It is part of the course's limit-order-book theory. It is not a study of Rule 605 execution probabilities.

## First papers to read

1. Foucault, Kadan, and Kandel, "Limit Order Book as a Market for Liquidity." The local PDF is the 31 October 2001 working paper. The syllabus cites the 2005 published paper. Verify the Review of Financial Studies citation before quoting it. This is the course model in which patience, the execution probability, and the waiting cost determine whether a trader supplies or demands liquidity. Our break-even probability is a reduced form of that trade-off, not a new equilibrium model.

2. Parlour (1998), "Price Dynamics in Limit Order Markets." On the syllabus. Not in the local papers folder. This is the endogenous market-versus-limit choice. The essay needs it for why order type cannot be treated as randomly assigned.

3. Puri, Sun, and Ye, "Best Execution Puzzles," presented at the 2026 EFA meetings. The syllabus summarizes it as best execution depending on cost, average speed, and the probability of extreme delay or non-execution. Katya Malinova's EFA discussion, checked on 27 November 2026, says the paper uses legacy Rule 605 for 2013–2016 off-exchange venues, and that its non-execution evidence is about marketable orders. The discussion also notes that amended collection began on 1 August 2026. This is the closest paper. It does not measure the share of passive orders that never become executable under the amended definition, and it does not construct the decision threshold that missing share implies. Read the paper itself before the literature review states that distinction as final. The discussion slides are not a substitute for the paper.

4. Glosten and Milgrom (1985). Course foundation for adverse selection. Read it so the realized-spread profiles are interpreted as post-execution price movement, with adverse selection as one possible component.

5. Kwan and Philip (2026), listed on the syllabus as "Reinforcement Learning in a Dynamic Limit Order Market." The syllabus summary says limit-order value depends on queue position, depth behind the order, volatility, the tick, and the option to cancel. Those are the state variables Rule 605 does not disclose. The paper explains why a passive order's value is only partly identified from the public report. Confirm the exact title and venue before citing.

Read immediately after those five, because it blocks a false contribution claim: Boehmer, "Dimensions of Execution Quality: Recent Evidence for U.S. Equity Markets." The SSRN version is dated 2004 and studies execution cost and speed with the original Rule 11Ac1-5 reports. Verify the journal version. The essay cannot claim as new that execution quality has more than one dimension or that Rule 605 can describe market-order execution.

## What this first search did not find

No paper found in this pass studies the amended August 2026 reports, or quantifies the economic value of the orders excluded until they become executable. The regulation is recent, so absence from a first search is not originality. The next literature pass should search SSRN and Google Scholar for the amended rule, for executable non-marketable limit orders, and for partial identification of execution probabilities. Boehmer and Puri, Sun, and Ye already use Rule 605. The remaining question is the one the amended population creates: a disclosed conditional outcome, an unobserved pre-executability failure rate, and an open-share residual even among covered resting orders.

## Contribution that survives this check

The paper can still do something those studies do not do, if the full reading confirms the overlap above.

- Use the amended reports, in which a non-marketable limit order appears only after it is executable and in which cancellations before that moment are omitted.
- Separate three observed dispositions of covered shares: executed, cancelled, and still unaccounted at month-end.
- Translate the unobserved pre-executability share into a break-even region for the market-versus-passive decision, by liquidity and size cell.
- Say when the disclosed statistics are already enough to reject passive execution, and when they leave the decision ambiguous.

That is a measurement and partial-identification contribution. It is not a new theory of the limit-order book, and it is not a causal estimate of the benefit of patience.
