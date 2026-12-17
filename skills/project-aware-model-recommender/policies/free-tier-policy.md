# Free-Tier Evidence Policy

A model is not “verified free” merely because a directory lists it, its public catalogue price is zero, or a test request succeeds using an account that might have credits.

## Required distinctions

- `ongoing-free`: provider documents a recurring free allocation with conditions.
- `promotional`: zero-cost access is time-limited or preview-only.
- `trial-credits`: a finite initial/periodic credit allocation.
- `card-required-free`: recurring free allocation requires a payment card.
- `subscription-bundled`: access is included in a paid or other subscription.
- `keyless-free`: no API key is required (still check quotas/terms).
- `local-self-hosted`: no hosted inference charge, but hardware/electricity/licence terms apply.
- `paid`: positive price or no free allocation.
- `unknown`: insufficient evidence.

## Evidence levels

1. `discovery-only`: a directory/name exists.
2. `model-metadata-only`: model limits/pricing/capabilities are listed.
3. `public-catalogue-only`: a public provider catalogue labels or prices a route at zero.
4. `third-party-source-claim`: a directory says the provider has a free tier.
5. `third-party-verified-claim`: a directory reports provider verification.
6. `third-party-live-probe-claim`: a directory says a real test request succeeded.
7. `third-party-live-unfunded-test-claim`: a source documents successful real requests using accounts with no credit/payment method attached.
8. `provider-official-confirmation`: current official provider documentation confirms the exact model's free eligibility and terms.

The evidence levels are not a legal guarantee and should be shown with source and timestamp. Multiple sources repeating one source's data are not independent corroboration.

## What each check proves

- `/v1/models` match: exact ID appears in a catalogue; not free entitlement.
- Zero price / `:free`: catalogue indicates zero price; check usage quotas/account conditions separately.
- Provider pricing page: provider documents a free tier; check if that exact model is eligible.
- Successful inference: this credential can obtain a completion; it does not prove the user's account is unfunded or the request will remain free.
- Unfunded test account: supports no-credit/no-card free access at that source's test time, but does not guarantee user's region/account eligibility.

## Strict recommendation policy

Strict V1 mode only accepts a fresh exact provider/model claim from one of two evidence paths: an active F24 route with provider slug, candidate endpoint and recent unfunded/no-card test timestamp; or an active exact LLMs.free offer from a provider marked verified with a recognized free/trial classification and a recent verification date. A generic directory claim, a live-probe label without free-tier terms, a zero-price catalogue row, or model metadata alone is not sufficient. Strict recommendations still retain source attribution and ask the user to check their own account terms. The `claims` mode includes weaker leads but must visibly mark them as provisional.

Never claim “free forever” unless official provider terms explicitly establish an ongoing tier. Even then, quotas and provider terms may change.
