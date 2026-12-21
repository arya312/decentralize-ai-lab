# Nosana experiment — preregistration and review
Status: credit claim submitted 22 Dec 2026; approval pending. Do not deploy or spend before authorized credits are available. Commitments in this document are experimental plan, not sponsor approval or actual charges.

## Measure in stages
1. Choose a compatible, licensed open-weight model served by the provider; record exact model ID, serving image/tag, GPU type and observed price/charging terms. Choose a small prompt set of synthetic prompts with fixed output cap and temperature. No personal, employer or participant records. Store only nonsensitive outputs and metadata.
2. Use Simple strategy, replica count one and bounded timeout. Record job ID, request time, ready time, health-check status, stop request time and actual billed duration. Verify that a job stopped. Do not assume a one-second quantum in real billing. Cap each stage within the granted credit balance.
3. Measure at least three independent stop/restart trials with real ready time; on each warm endpoint, issue fixed prompts sequentially (including the initial request). `docs/remote_probe.py` is an initial authorized HTTPS endpoint probe. It returns elapsed wall time and provider token usage; these are network/request observations, not GPU lifecycle timings.
4. Record HTTP errors and timeouts without silently dropping failed attempts. Record total charge from the provider rather than a sticker price estimate. Calculate cost per successful request (all charges / successful requests), p50 and p95 end-to-end latency, completion rate, cold-start duration and billed idle time. Report n and individual run data. Do not compare the toy CPU classifier timings directly to a remote LLM as an acceleration factor.
5. Use actual observed startup, service and charging parameters to rerun the four policies. Clearly identify replay modeled estimates and independently measured provider timings/bills. A real adaptive lease manager is not yet deployed.
6. Publish a second article only when the actual GPU evidence is collected and verified. A small sample can illustrate tradeoffs, not prove provider economics across the market.

## CLA
Use only the generated fictional artifacts from results/cla-anchor. Confirm wallet/account ownership, storage price and authorization before any permanent publication. Upload the canonical manifest and record bundle, obtain real transaction IDs, retrieve bytes from a separate gateway and compare SHA-256 against the trusted expected digest. Disclose that a manifest verifies integrity, not legal authenticity or correctness. No private or revocable data may be anchored.

## Nuef
Remote testing must use generated fictional windows only. Record bytes for actual request bodies, latency, failure/abstention behavior and any data retention terms. The current local stress results identify service degradation under synthetic shifts, not clinical efficacy.
