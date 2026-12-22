# blitz-api-py — Project Context

> Source-of-truth reference for maintaining and extending this repo. Read this
> before making changes so you don't re-derive decisions already made.
> Companion docs: [`README.md`](../README.md) (users), [`CONTRIBUTING.md`](../CONTRIBUTING.md)
> (dev workflow + release setup), [`CLAUDE.md`](../CLAUDE.md) (agent quick rules).

---

## 1. What this repo is

The official **typed Python SDK for the Blitz API** (https://blitz-api.ai), a B2B
data / GTM REST API (people & company search, contact enrichment, utilities).

Two design mandates from the project owner, which everything else serves:

1. **As strongly typed as possible** — prevent user mistakes via static typing
   (IDE autocomplete + mypy/pyright) *and* runtime validation.
2. **Automated releases on `main`** — merging to `main` publishes to PyPI with no
   manual token handling.

Distribution name: **`blitz-api-py`** (PyPI). Import name: **`blitz_api`**.

---

## 2. The Blitz API (what we wrap)

- **Base URL**: `https://api.blitz-api.ai`
- **Auth**: `x-api-key` HTTP header (NOT `Authorization`). Key from
  [app.blitz-api.ai](https://app.blitz-api.ai).
- **Rate limit**: set by the plan — 5 req/s on the free trial, 10 on Start, 25 on Scale,
  custom on Build Your Infra; plans created before 2026-09-30 run at 50 — and counted
  **per account and per endpoint** over a 1-second window (every key of the account shares
  it; each endpoint has its own budget). The account's value is in
  `key-info.max_requests_per_seconds` (may be `"unlimited"`) and, live, in
  `fair_usage.rate_limit`. The SDK's client-side default stays at **5 rps**, the free-trial
  limit.
- **OpenAPI**: 3.1.0. `https://api.blitz-api.ai/openapi` reports `info.version` `1.0.0`;
  the docs-site mirror (`docs.blitz-api.ai/api-reference/v2.openapi.json`) says `2.0.0`.
  They are two different documents — the live endpoint is the one `gen_enums.py --fetch`
  reads and the one to audit against. All endpoints are `/v2/...`.
- **Status conventions**: 400 body that is not valid JSON (the SDK always sends JSON) ·
  401 invalid/missing key, or a valid key without access to the route · 402 insufficient
  records · 404 unknown path, or key-info found no billing account (`"Customer not found"`);
  an unknown key is a 401 · 422 invalid request body (e.g. a filter list over its cap,
  `null` on a required field, or since 2026-09-28 an unknown field at any depth), with body
  `{success: false, message, errors: [{field, message}]}` — `message` sums up the first
  three problems, `errors` lists up to 20, each with its full field path · 423 account
  locked (`{blocked: true, message}`) · 429 rate limited (the SDK waits `Retry-After`, 1 s
  from the API; 60 s if absent, capped at 120 s) · 503 search temporarily unavailable on
  the fourteen search, jobs, TAM, company-distribution and Signals endpoints (`{success: false, found: false, message}`, nothing
  charged, retriable) · 5xx server error. No special-casing in the SDK: 422 and 423 are
  non-retried `APIStatusError`s (`err.body["errors"]` holds the field list), and 503 retries
  as a `ServerError`.

### Endpoint → method → response model (all 29)

| HTTP | Path | SDK method | Response model |
| --- | --- | --- | --- |
| GET | `/v2/account/key-info` | `account.key_info()` | `KeyInfo` |
| POST | `/v2/search/waterfall-icp-keyword` | `search.waterfall_icp()` | `WaterfallIcpResponse` |
| POST | `/v2/search/employee-finder` | `search.employee_finder()` | `PageNumberPage[Person]` |
| POST | `/v2/search/people` | `search.people()` | `CursorPage[Person]` |
| POST | `/v2/search/companies` | `search.companies()` | `CursorPage[Company]` |
| POST | `/v2/jobs/search` | `jobs.search()` | `CursorPage[Job]` |
| POST | `/v2/jobs/company` | `jobs.company()` | `CursorPage[Job]` |
| POST | `/v2/company/tam-by-jobs` | `company.tam_by_jobs()` | `CursorPage[TamByJobsMatch]` |
| POST | `/v2/company/tam-by-people` | `company.tam_by_people()` | `CursorPage[TamByPeopleMatch]` |
| POST | `/v2/enrichment/person` | `enrichment.person()` | `PersonEnrichmentResponse` |
| POST | `/v2/enrichment/email` | `enrichment.email()` | `EmailEnrichmentResponse` |
| POST | `/v2/enrichment/phone` | `enrichment.phone()` | `PhoneEnrichmentResponse` |
| POST | `/v2/enrichment/email-to-person` | `enrichment.email_to_person()` | `EmailToPersonResponse` |
| POST | `/v2/enrichment/phone-to-person` | `enrichment.phone_to_person()` | `PhoneToPersonResponse` |
| POST | `/v2/enrichment/company` | `enrichment.company()` | `CompanyEnrichmentResponse` |
| POST | `/v2/enrichment/domain-to-linkedin` | `enrichment.domain_to_linkedin()` | `DomainToLinkedinResponse` |
| POST | `/v2/enrichment/linkedin-to-domain` | `enrichment.linkedin_to_domain()` | `LinkedinToDomainResponse` |
| POST | `/v2/enrichment/company-distribution-by-country` | `enrichment.company_distribution_by_country()` | `CompanyDistributionByCountryResponse` |
| POST | `/v2/enrichment/company-distribution-by-department` | `enrichment.company_distribution_by_department()` | `CompanyDistributionByDepartmentResponse` |
| POST | `/v2/utils/current-date` | `utils.current_date()` | `CurrentDateResponse` |
| GET | `/changelog/` | `changelog.list()` | `list[ChangelogEntry]` |
| POST | `/v2/feedback` | `feedback.send()` | `FeedbackResponse` |
| POST | `/v2/identity/person-match` | `identity.person_match()` | `PersonMatchResponse` |
| POST | `/v2/identity/company-match` | `identity.company_match()` | `CompanyMatchResponse` |
| GET | `/v2/privacy/opt-outs` | `privacy.opt_outs()` | `CursorPage[OptOut]` |
| POST | `/v2/signal/company-employee-growth` | `signal.employee_growth()` | `EmployeeGrowthResponse` |
| POST | `/v2/signal/company-employee-growth-by-job-title` | `signal.employee_growth_by_job_title()` | `EmployeeGrowthByJobTitleResponse` |
| POST | `/v2/signal/company-job-posting-growth` | `signal.job_posting_growth()` | `JobPostingGrowthResponse` |
| POST | `/v2/signal/company-job-posting-growth-by-job-title` | `signal.job_posting_growth_by_job_title()` | `JobPostingGrowthByJobTitleResponse` |

### How to re-derive the API surface (IMPORTANT)

The API spec/docs are public. To inspect or refresh:

- Fetch the OpenAPI spec from `https://api.blitz-api.ai/openapi` and use `jq`
  against it, e.g. `jq '.paths["/v2/search/people"].post.requestBody...'`.
- The `.md` mirror of any docs page is at `https://docs.blitz-api.ai/<path>.md`,
  and the index is at `https://docs.blitz-api.ai/llms.txt`.

---

## 3. THE crux: why response models are hand-written

This is the single most important fact about this codebase:

- **Request bodies in the spec are richly typed** — nested objects, `required`,
  defaults, and large `enum`s (e.g. the ~536-value `industry`). These are modeled
  precisely (`TypedDict` filters + generated enums).
- **Response bodies were example-only** when the models were written — every response
  schema was `{"type": "object", "example": {...}}` with **no `properties`**. An
  off-the-shelf OpenAPI generator (openapi-python-client, datamodel-code-generator)
  would have emitted `dict[str, Any]` for every response → unacceptable for mandate #1.

Therefore **response models are hand-derived** and stay that way. As of the 2026-09-02
refresh the live spec **does** publish real response `properties` (per-field types,
`required`, nullability), so it is now a usable *audit* source: flatten it and diff it
against the models to catch renames and additions (see the "Audit the response models"
playbook in §10). It is still not the *generator* input — the hand-written models carry
the superset/`Optional` design (§5), the shared-model reuse, and the docstrings that a
generator would flatten away. The accepted trade-off is unchanged: when the API changes a
response shape, a human updates the model (the `extra="allow"` base means new fields don't
break anything in the meantime — see §5).

---

## 4. Architecture map

```
src/blitz_api/
  __init__.py        Public surface: BlitzAPI, AsyncBlitzAPI, exceptions, __version__,
                     and a few common types. Full types under blitz_api.types.
  _version.py        Single source of version. Line has `# x-release-please-version`
                     so release-please bumps it. hatchling reads it (dynamic version).
  _constants.py      Base URL, env-var name, header name, timeout, retry count,
                     default rate (5 rps), default 429 wait (60s), User-Agent.
  _exceptions.py     Exception hierarchy (see §6).
  _rate_limit.py     RateLimiter + AsyncRateLimiter: sliding-window limiters (<= rps per
                     rolling 1s). Clock & sleep injectable (monotonic=, sleep=) for tests.
  _base_client.py    IO-FREE shared logic: to_jsonable() (enum->value, drop None),
                     _retry_after_seconds() (parse Retry-After: delta or HTTP-date),
                     BaseClient (api-key resolution, _build_url, _build_headers,
                     _should_retry, _should_retry_exception, _backoff_seconds,
                     _retry_delay (clamped to MAX_RETRY_WAIT), _make_status_error,
                     _parse_model (wraps json/pydantic errors -> APIResponseValidationError)).
                     _STATUS_EXCEPTIONS maps code->exception.
  _compat.py         AsyncSleep/SyncSleep + TimeoutParam type aliases. The async ones are
                     token-renamed by gen_sync (the generator can't rewrite Awaitable[...]).
  _client_async.py   AsyncBlitzAPI (async). Owns an httpx client + a per-endpoint rate
                     limiter registry (_limiter_for) and implements _request() (the retry
                     loop). HAND-WRITTEN SOURCE.
  _client_sync.py    BlitzAPI (sync). GENERATED from _client_async.py by gen_sync.py.
  _client.py         Thin re-export of BlitzAPI + AsyncBlitzAPI (stable import path).
  resources/         One module per OpenAPI tag group.
    _async/<g>.py    Async resource classes (AsyncAccountResource, ...). HAND-WRITTEN SOURCE.
    _sync/<g>.py     Sync resource classes (AccountResource, ...). GENERATED by gen_sync.py.
    __init__.py      Re-exports both flavours.
  types/
    _models.py       BlitzModel (base for all responses, extra="allow", see §5) +
                     BlitzResponse (adds the fair_usage envelope; base for top-level
                     responses and BasePage) + FairUsage / FairUsageRateLimit +
                     BlitzList (Annotated list type that coerces null->[], see §5).
    shared.py        Person, Experience, Education, Certification, Location, HQ,
                     Company.
    enums.py         GENERATED. Industry (536) + CompanyType/EmployeeRange/Continent/
                     SalesRegion/JobFunction/JobLevel/LastFundingType/Seniority/EmploymentType/
                     WorkArrangement/MxProvider (66). Never hand-edit (see §7).
    filters.py       Request TypedDicts (CompanyFilter, PeopleFilter, CascadeTier,
                     TamJobFilter, TamPeopleFilter, ...)
                     and *Value type aliases (e.g. IndustryValue = Industry | str).
    account.py       KeyInfo, ActivePlan, SearchLimit
    search.py        WaterfallIcpResponse, WaterfallIcpMatch (the paginated search results
                     return the page classes below, not per-endpoint models)
    enrichment.py    8 enrichment response models + EmailMatch + the two company-distribution
                     responses (CompanyDistributionByCountryResponse / *ByDepartment*) + per-item models
    company.py       TamByJobsMatch / TamByPeopleMatch (both TAM builders are paginated,
                     so they return the page class below, not a per-endpoint model)
    utils.py         CurrentDateResponse
    feedback.py      FeedbackResponse (a plain BlitzModel: the spec gives it no fair_usage)
    identity.py      PersonMatchResponse / CompanyMatchResponse + PersonMatch, CompanyMatch,
                     MatchPastExperience
    privacy.py       OptOut (privacy.opt_outs is paginated, so it returns the page class below)
    signal.py        EmployeeGrowthResponse / EmployeeGrowthByJobTitleResponse /
                     JobPostingGrowthResponse / JobPostingGrowthByJobTitleResponse + GrowthMonth
    __init__.py      Re-exports the public type surface (grouped).
  _pagination_base.py   BasePage — shared pagination state/context + _bind (no async).
  _pagination_async.py  AsyncPaginator/AsyncCursorPage/AsyncPageNumberPage. HAND-WRITTEN SOURCE.
  _pagination_sync.py   Paginator/CursorPage/PageNumberPage. GENERATED by gen_sync.py.
  py.typed           PEP 561 marker (ships in the wheel; makes our types visible).

scripts/gen_enums.py        --fetch pulls the live OpenAPI spec → rewrites the
                            openapi/enum-source.json cache + types/enums.py; --check guards drift (offline).
scripts/gen_sync.py         Regenerates the sync client+resources from the async source
                            (token-rename + strip async/await via tokenize-rt). --check guards drift.
openapi/enum-source.json    GENERATED cache of enum value lists (offline codegen source; see §5/§7).
tests/                       pytest + pytest-httpx + pytest-asyncio (see §8).
examples/                    quickstart.py, async_quickstart.py (type-checked docs).
.github/workflows/           ci.yml, release.yml, pr-title.yml (see §9).
release-please-config.json, .release-please-manifest.json   release automation config.
```

### Request flow
`resource.method(...)` builds a body dict → `client._request(method, path, body, cast_to,
timeout)` → `to_jsonable(body)` *and* `to_jsonable(params)` (enum→value, strip None, at
every depth — resources never filter their own arguments) → await a rate-limit slot
(sliding window, per-endpoint limiter keyed by path) → httpx dispatch → on success `_parse_model` (wraps bad bodies as
`APIResponseValidationError`); on non-2xx map to an exception; on 429/5xx retry per policy,
on connect/pool transport errors retry, on read/write timeout raise.

---

## 5. Design decisions & rationale (the "why")

Confirmed with the owner up front:

- **Pydantic v2 for responses + TypedDict for requests.** Runtime validation +
  attribute access + autocomplete for outputs; static-only, zero-overhead, dict-literal
  ergonomics for inputs. (Considered & rejected: zero-dependency dataclasses — no
  runtime validation, more boilerplate.)
- **Both sync (`BlitzAPI`) and async (`AsyncBlitzAPI`)** over **httpx**, sharing a
  pure `BaseClient`. (Cheap to build together; costly to retrofit async later.) The
  **async side is the hand-written source of truth; the sync side is generated** from it
  by `scripts/gen_sync.py` (the unasync technique: strip `async`/`await`, token-rename
  `AsyncBlitzAPI`→`BlitzAPI`, etc.). This removes the sync/async duplication while keeping
  both fully, explicitly typed — Python can't make one function both sync and async, and a
  runtime/metaprogramming dedup would have sacrificed mandate #1. A CI drift guard
  (`gen_sync.py --check`) fails the build if the generated files are stale, exactly like
  the enum guard.
- **release-please PR gate** → tag → **PyPI Trusted Publishing (OIDC)**. Avoids
  releasing on every trivial commit and stores no token. (See §9.)
- **Distribution `blitz-api-py`, import `blitz_api`.**

Internal decisions worth preserving:

- **`extra="allow"` on `BlitzModel`** (`types/_models.py`) — forward compatibility.
  New API response fields are preserved (reachable via `model.model_extra`) instead
  of raising. Known fields stay precisely typed. This is what lets hand-written
  models survive API additions without an SDK release.
- **The `fair_usage` envelope lives on a `BlitzResponse` base, not on `BlitzModel`.**
  Every `/v2` response carries a `fair_usage` block (records used/remaining, reset time,
  rate-limit headroom, request id) — but only at the *top level*. Nested entities
  (`Person`, `Company`, `Location`, ...) don't have it, so putting the field on
  `BlitzModel` would have lied about every nested model. `BlitzResponse(BlitzModel)` adds
  `fair_usage: FairUsage | None` and is the base for the top-level response models and for
  `BasePage`, so pages expose it too — each page carries the block of the request that
  fetched *it*, which is what makes it usable for metering a long auto-paged run.
  `Optional` because the public `/changelog/` endpoint isn't metered (and old recorded
  payloads predate the rollout). `FairUsage.rate_limit` is `Optional` for the same honest
  reason: the API omits it on `account.key-info`, which is not rate limited. The block is
  also attached to every JSON error body (since 2026-11-17; before, only to `402`), with
  only `records_used` and `request_id` always set, so `APIStatusError.fair_usage` parses it there
  (`_parse_fair_usage` never raises — a malformed block yields `None` rather than masking
  the API's own error).
- **`null` list fields are coerced to `[]` by a type, not a validator.** The spec types a
  person's `education`/`skills`/`certifications` and a company's `specialties` as
  `array | null`, and `GET /changelog/` really does send `null` rather than `[]` for an
  empty `affected_endpoints`/`links` (the spec types those two as plain arrays, so the
  coercion there is observed behaviour, not schema). A bare `list[T] = []` field **rejects** `null`
  (`ValidationError`). The fix is `_models.BlitzList[T]` —
  `Annotated[list[T], BeforeValidator(...)]` — used as the field's annotation, so the
  coercion travels with the type. Chosen over a `field_validator("a", "b", …)` on each
  model because that form names its fields as **strings**: adding a nullable list field
  means remembering to also extend a string tuple somewhere else in the class, and nothing
  catches you when you don't. `BlitzList` makes the field self-declaring and that class of
  mistake unrepresentable. `Person.experiences` uses it too even though the spec currently
  marks it non-nullable — uniform across the four person lists beats tracking which single
  one upstream has not yet loosened. **The rule is exhaustive**: every field the spec types
  `array | null` is a `BlitzList`, so a caller never needs a `None` guard on a list. Audited
  against the live spec on 2026-09-22 — the remaining plain `list[T] = []` fields
  (`allowed_apis`, `active_plans`, `all_emails`, `other`, both `distribution`s, the waterfall
  `results`) are all non-nullable upstream. If you add a nullable list, use `BlitzList`
  — **unless `null` and `[]` are different answers.** `mx` (`Company.mx`,
  `EmailEnrichmentResponse.mx`, `EmailMatch.mx`, added 2026-10-15) is the one such field: the
  spec and changelog say `null` means "no MX data for the domain yet" while `[]` means "the
  domain takes no mail", so it is `list[MxRecord] | None` and a caller *should* branch on
  `None`. Coercing would silently turn "unknown" into "has no mail server".
- **The `Tam*Filter` request types extend their base, they don't restate it.**
  `TamJobFilter(JobFilter)` and `TamPeopleFilter(PeopleFilter)` add only the keys the TAM
  endpoints have on top of the shared criteria. This replaced a flat copy-paste convention
  whose stated rationale — "so the shared `JobFilter` never gains `min_per_company`" — was
  simply wrong: inheriting *never* mutates the parent. Measured both forms against mypy and
  pyright, and they are **identical** on every case that matters: a dict literal carrying
  `min_per_company` is rejected by `search.people` either way; a *declared*
  `TamPeopleFilter` variable is accepted by `search.people` either way (TypedDict
  assignability is structural, so the flat copy never bought that protection); resolved
  key sets and required/optional splits match exactly. The copy therefore bought nothing
  and cost a guaranteed drift point between two types the API documents as taking *the
  same input*. If you re-flatten these, you are re-introducing that drift for no
  type-safety gain — the one honest cost of inheritance is that an IDE hover on the child
  shows only the added keys.
- **Superset models with nullable fields, not per-endpoint duplicates.** The API
  returns slightly different shapes for the "same" object across endpoints. We model
  one `Person`/`Company`/`Experience`/etc. with the union of fields, all `Optional`.
  Example: `Location` carries `continent`/`postal_code`/`street_address` on a person but
  not on an `Experience.job_location`. Absence is honestly `None`. (Two older examples
  cited here were wrong and have been dropped: `Experience.company_name` is returned by
  every person-returning endpoint, not just `search.people`, and `HQ.postcode`/`street`
  are returned by nothing — see §7.)
- **Pagination uses auto-paging page objects** (see §11 decision log). Cursor-based
  endpoints (`people`/`companies`, `jobs.*`, both TAM builders, `privacy.opt_outs`) return
  `CursorPage[T]`; the
  page-based `employee_finder` returns `PageNumberPage[Person]` (`Async*` twins for the
  async client).
  Iterating a page transparently fetches the next one; `.auto_paging_iter(max_items=)`,
  `.iter_pages(max_pages=)`, and `.get_next_page()` give bounded / per-page / manual control.
  `waterfall_icp` is not paginated — it returns `WaterfallIcpResponse` wrapping
  `{icp, ranking, person}` matches. Page classes live in `_pagination_async.py` (→ generated
  `_pagination_sync.py`) with shared state in `_pagination_base.py`.
- **`str`-backed enums that also accept raw strings.** Enums subclass `str` and the
  request filter aliases are `Enum | str` (e.g. `IndustryValue = Industry | str`), so
  a value missing from the generated taxonomy never blocks a caller. `to_jsonable`
  serializes enums to `.value`.
- **Generated `enum-source.json` cache, pulled from the live spec.** `gen_enums.py
  --fetch` walks the live OpenAPI spec (`https://api.blitz-api.ai/openapi`), maps each
  inlined enum to a class by its owning request property (`PROPERTY_TO_CLASS`), collapses
  the 6–12 byte-identical duplicate occurrences, and caches just the de-duplicated value
  lists in `openapi/enum-source.json` (99% of the 130 KB spec is repeated enum arrays, so
  we don't vendor the whole thing). That cache is the **offline** drift-guard source: the
  default render and `--check` read it without the network, so per-PR CI never breaks when
  the spec endpoint is down or changes — refreshes land as deliberate `--fetch` PRs, and a
  release-time gate blocks shipping enums stale vs prod (§9). The generator **throws**
  rather than silently shrink output if a mapped enum goes missing upstream or its
  occurrences diverge, and warns-and-ignores unmapped enums. If you need the full spec,
  fetch it from the public OpenAPI endpoint (§2).
- **Client-side rate limiter is a per-process sliding window, applied per endpoint.** At
  most `rps` requests may begin in any rolling 1-second window (`_rate_limit.py`), matching
  the Blitz docs' per-rolling-second wording and the official reference client. A token
  bucket was rejected: its initial capacity lets a fresh client fire `rps` requests *and*
  refill within the first second, briefly doubling the rate — the exact pattern the docs say
  triggers 429 on bulk runs. Default 5 rps — the free-trial limit (Start is 10, Scale 25),
  which leaves throughput on the table for anyone who raises it to their key's
  `max_requests_per_seconds`. `rate_limit_rps=None` disables it.
  (Auto-detecting the limit from `key-info` on first call was considered but not
  implemented — would add a surprise network call on construction.)
  The client holds **one limiter per endpoint path**, built lazily in
  `AsyncBlitzAPI._limiter_for` and keyed by the request path (`self._rate_limiters: dict`),
  so each endpoint throttles independently — the rate limit on `.email` is separate from
  `.phone`. This mirrors the *server*, whose limit is also per endpoint — 5 RPS on
  `/enrichment/email` and 5 RPS on `/enrichment/phone` run concurrently, and
  `key-info.max_requests_per_seconds` is the per-endpoint budget — so a single client stays
  under the limit on every endpoint without endpoints competing. `blitz-api-js` does the
  same (a token-bucket limiter per endpoint), so the two SDKs stay in parity; only the
  algorithm differs (sliding window vs. token bucket). The remaining overflow case is
  **multiple processes** sharing one endpoint's budget, which leans on the 429 → retry
  backstop.
- **Retry policy:** 429 → wait `Retry-After` (delta-seconds or HTTP-date), else 60 s,
  **clamped to `MAX_RETRY_WAIT_SECONDS` (120 s)** so a pathological header can't sleep the
  client for hours; 5xx → exponential backoff + jitter; **401/402/404 → raise
  immediately, no retry** (retrying wastes records/time). Transport errors are split by
  whether the request could already have been processed: **connect timeout / connect
  error / pool timeout → retry** (nothing was sent); **read/write timeout → raise
  immediately** (`_should_retry_exception`) — retrying a billable POST that the server
  already processed would double-charge the caller. Up to `max_retries` (default 3).
- **Successful responses are validated inside the error hierarchy.** `_parse_model` wraps
  `response.json()` and `model_validate()`; a 2xx body that isn't JSON (proxy HTML, empty
  body) or doesn't match the model raises `APIResponseValidationError(BlitzError)` instead
  of leaking a raw `json`/`pydantic` error, honouring "catch `BlitzError` for anything".
- **Per-call `timeout=`** is accepted on every resource method (and threaded through
  `_request`), since the docs recommend different timeouts per endpoint (10 s search, 20 s
  validation). Passing both `http_client` and `timeout` raises `ValueError` (a supplied
  client carries its own timeout) rather than silently ignoring one.
- **Enum filter typing is advisory, not enforced.** `IndustryValue = Industry | str`
  collapses to `str` for the type checker (the enums subclass `str`), so the taxonomy is
  an autocomplete aid; a typo'd value is sent as-is, not caught by mypy. Deliberate
  "never blocked" trade-off (see §7).
- **Tooling suppressions (deliberate, localized):**
  - `pyright`: `reportPrivateUsage = false` — resources call the client's internal
    `_request` across modules; this is internal encapsulation, not a public-API
    concern (mypy allows it).
  - `ruff`: `extend-exclude` the generated `types/enums.py` (the generator owns its
    formatting; a CI drift guard verifies it). `RUF012` ignored under `types/*` —
    `= []` defaults are safe on Pydantic models (deep-copied per instance) and keep
    pyright happy (it infers type from the annotation). `RUF022` ignored — `__all__`
    is grouped by category, not alphabetized.
  - mypy uses the `pydantic.mypy` plugin and is `strict`.

---

## 6. Exception hierarchy (`_exceptions.py`)

```
BlitzError
├── APIConnectionError → APITimeoutError      # request never completed
├── APIResponseValidationError                # 2xx body not JSON / not the expected shape; .response, .status_code, .request_id
└── APIStatusError                            # non-2xx; .status_code, .body, .message, .request_id
    ├── AuthenticationError       # 401
    ├── InsufficientRecordsError  # 402
    ├── NotFoundError             # 404
    ├── RateLimitError            # 429 (only after retries exhausted)
    └── ServerError               # 5xx (only after retries exhausted)
```
Unmapped non-2xx → generic `APIStatusError` (or `ServerError` for any 5xx).
The `InsufficientCreditsError` alias of the `402` class (deprecated in 2.3) was **removed
in 4.0.0**; `tests/test_exceptions.py` pins its absence so it is not reintroduced.

---

## 7. Data-model specifics & known quirks

- **`Industry` has 536 unique values** including upstream data-quality oddities:
  near-duplicates (`"Airlines and Aviation"` vs `"Airlines/Aviation"`, `"Hospitals"`
  vs `"Hospitals and Health Care"`) and one double-escaped value,
  `"Women\\'s Handbag Manufacturing"` (two literal backslashes + apostrophe). These
  are pulled straight from the live spec and kept **byte-for-byte** — they round-trip
  through the `--fetch` → `enum-source.json` (`json.dumps`) → `enums.py` (`repr`) pipeline
  unchanged — so requests match the API. Do not "fix" them.
- **`Industry.UNKNOWN` (`"Unknown"`) is a bucket, not an industry.** Added upstream
  2026-09-16 and appended at the *end* of the taxonomy (the generator preserves spec
  order, so it is the last member, not alphabetical). It is directional: additive in
  `include`, subtractive in `exclude`. **What it matches depends on the endpoint** (widened
  2026-09-17): companies with no industry on file everywhere, *plus* people with no company
  on `search.people` / `company.tam_by_people`, *plus* postings with no company on
  `jobs.search` / `company.tam_by_jobs`. `search.companies` keeps the narrow meaning.
  Documented on `IndustryFilter`, since the semantics live with the filter rather than the
  enum.
- **Generated enum member names** are an upper-snake slug of the value
  (`"IT Services and IT Consulting"` → `IT_SERVICES_AND_IT_CONSULTING`); collisions
  get a numeric suffix. The `.value` is always the exact API string.
- **`waterfall_icp` response shape came from the docs** when it was modelled (its OpenAPI
  example was `null`); the live spec now types it. Shape: `{results: [{icp, ranking, person}]}`.
- **`Company.linkedin_id` is an int**; `Person`/`Experience` linkedin ids are strings.
- **`Location` is one superset model over three differently-sized spec sites — the extras
  are deliberate.** `Person.location` carries all six keys (`city`, `state_code`,
  `country_code`, `continent`, `postal_code`, `street_address`); `Experience.job_location`
  has only `city`/`state_code`/`country_code`; a job's `location` (`jobs.search`,
  `jobs.company`) has only `city`/`country_code`. Every field is optional, so a key a given
  site doesn't list reads `None` there. This is the §5 superset convention (a key is a defect
  only if it appears at *no* site for the type), and the alternative — three near-identical
  location models — would make every `Person`/`Experience`/`Job` consumer branch on which one
  it holds. Audit output will list the missing-at-this-site keys as SDK-only; that is
  expected, not drift.
- **`Company.mx` is returned by `enrichment.company` only.** It is on the shared `Company` model
  (superset convention, §5) so it reads `None` on `search.companies` and the TAM builders' companies,
  whose schemas don't list it — audit output will show it SDK-only at those three sites; expected.
  Note `null` vs `[]` are distinct there (§5).
- **Response schemas in the spec are closed, except around `Person`** — 238 of the 245
  response object schemas carry `additionalProperties: false`, and most list every key as
  `required`. So the spec's key set for those objects is *exhaustive*: an SDK field absent
  from it is not "maybe undocumented", it provably cannot be returned. The 7 open ones are
  the `Person` objects (`search.people` / `employee_finder` results, `person` on
  `enrichment.person` and the two reverse lookups) and the waterfall result items and their
  `person`: the API may send keys there that the spec doesn't list, which `extra="allow"`
  keeps. That makes a full model audit mechanical; see the §10 playbook.
- **`HQ.postcode` and `HQ.street` are deliberate extras — keep them.** The spec lists neither:
  every `hq` object in the live spec — `search.companies`, `enrichment.company`, `tam_by_jobs`,
  `tam_by_people` — has exactly `city`/`state`/`country_code`/`country_name`/`region`/
  `continent`, closed and all required, and the strings `postcode` and `street` occur **zero**
  times in the live spec, the docs-site mirror and the published docs, so they read `None` on
  every response. They stay by maintainer decision (2026-10-15, taken while weighing their
  removal as a `feat!:` / 5.0.0). Reasons on record: they shipped in a released version;
  keeping them costs nothing at runtime (`Optional`, `None`); and removing them would turn
  that silent `None` into an `AttributeError` for anyone who reads them — the same trade the
  repo made for `Person.profile_picture_url`, except that field *is* in the spec. This
  **reverses** the earlier plan to confirm with the API owner and drop both in the next
  major, so do not reopen it from an audit hit. It does not loosen the rule for *new* fields:
  a response field still has to be traceable to the live spec (§10) — the lesson of the three
  phantom `Company` fields removed in 4.0.0.
- **`Person.profile_picture_url` is always `null`** since 2026-09-15. The API kept the key
  so clients don't break, so the field stays on the model (typed, documented) rather than
  being removed — removing it would turn a silent `None` into an `AttributeError` for no gain.
- **`Education` has no `field_of_study`.** The API folded it into `degree` on 2026-09-15
  (`"Bachelor of Science, Industrial Engineering"`). Removed outright, no alias — the
  spec-faithful precedent; `extra="allow"` keeps any stray value reachable.
- **`Person.headline` is derived**, not the profile's free-text headline: the API builds it
  from the first entry of `experiences` (the matched position on the searches) as
  `"<job title> | @<employer>"`.
- **Search filter lists are capped at 50 entries** server-side (422 past that), except the
  lists in a `waterfall_icp` tier's `location`, capped at 10 (2026-10-20), and the country
  code lists, which take up to 150 codes on every endpoint (2026-12-21); `cascade` itself
  is capped at 10 tiers. A `RangeFilter` whose `min` exceeds its `max`
  is also a 422 as of 2026-09-16 (`max: 0` still means unbounded). Documented in
  `filters.py`, not enforced — the SDK doesn't pre-validate list lengths or range
  ordering (same posture as the advisory enum typing).

---

## 8. Tooling & local commands

uv + hatchling. Python floor **3.10** (3.9 is EOL). Runtime deps: `httpx`,
`pydantic` (v2), `typing-extensions`.

```bash
uv sync                              # install runtime + dev deps
uv run ruff check . && uv run ruff format .
uv run mypy                          # strict; includes src, tests, scripts, examples
uv run pyright                       # strict
uv run pytest                        # 219 tests, sync + async
uv run python scripts/gen_enums.py --check   # enum drift guard
uv run python scripts/gen_sync.py --check    # sync-client/resources drift guard
uv build                             # sdist + wheel (wheel includes py.typed)
```

Tests use `pytest-httpx` (mocks httpx transport for ALL clients created in-test),
`pytest-asyncio` (auto mode), and a `FakeClock`/`SleepRecorder` (in `conftest.py`)
so retry/rate-limit tests never actually sleep. Example payloads live in `tests/data.py`.

---

## 9. Release automation

`release-please` (config: `release-please-config.json`, manifest:
`.release-please-manifest.json`; `release-type: python`) maintains a Release PR from
**Conventional Commits**. Merging it bumps `_version.py` (via the
`x-release-please-version` marker in `extra-files`), updates `CHANGELOG.md`, tags, and
creates a GitHub Release. The `publish` job in `release.yml` then runs `uv build` and
`pypa/gh-action-pypi-publish` using **OIDC Trusted Publishing** — no stored token.

- `pyproject.toml` version is **dynamic** (hatch reads `_version.py`); the manifest is
  release-please's source of truth for the current version.
- `pr-title.yml` lints PR titles (squash-merge uses the title as the commit subject).
- **Enum sync gate.** Before building, the `publish` job runs `gen_enums.py --fetch` and
  fails the release if the rendered `enums.py` drifted from the live spec — the only place
  CI touches the network for enums (per-PR `ci.yml` stays offline). It diffs only `enums.py`
  (not the cache's `spec_version`/`_comment` metadata), so a version-only bump never
  spuriously blocks a release.
- **One-time human setup** (PyPI trusted publisher, GitHub `pypi` environment, branch
  protection, Actions PR permission) and the **first-release nuance** are documented
  in [`CONTRIBUTING.md`](../CONTRIBUTING.md). The pipeline cannot publish until that
  setup is done.

---

## 10. Playbooks for common updates

### Refresh enums from the live spec
1. `uv run python scripts/gen_enums.py --fetch` — pulls the live OpenAPI spec, de-dups,
   and rewrites both `openapi/enum-source.json` and `types/enums.py`. Do **not** hand-edit
   either file.
2. Review the diff (a value change is a real taxonomy update; metadata-only churn is fine)
   and commit both files in a `feat:`/`fix:` PR.
3. CI's offline drift guard (`gen_enums.py --check`) fails if `enums.py` is stale; the
   release-time gate (§9) blocks any publish whose enums drifted from prod.

### Audit the response models against the live spec
The spec now publishes real response `properties`, so a refresh is a diff, not a re-read:

1. `curl -s https://api.blitz-api.ai/openapi -o /tmp/spec.json`.
2. Walk `paths[*][method].responses["200"].content["application/json"].schema` and flatten
   it to `path.field: type` lines (a ~40-line `jq`/Python script), then compare against the
   models in `types/`. Renames and new fields fall straight out of the diff.
   **Expected SDK-only keys — deliberate, not drift** (§7, §12): `Location` fields a site
   doesn't list (`job_location.continent`/`postal_code`/`street_address`; jobs
   `location.continent`/`postal_code`/`state_code`/`street_address`), `HQ.postcode` and
   `HQ.street` at every `hq` site, and `total_results` on `tam_by_jobs`/`tam_by_people` (the
   shared `CursorPage` declares it; those two endpoints omit it, so it stays `None`), and `Company.mx` at
   the three non-enrichment company sites (`results.mx` on `search.companies`, `results.company.mx` on both TAM
   builders). Anything
   *else* that is SDK-only is a real finding.
3. `GET https://api.blitz-api.ai/changelog/` is the narrative companion — it names the
   breaking renames and dates them, which the schema diff alone can't tell you.
4. Apply changes to the models, add fixtures in `tests/data.py`, and run §8.

### Add a new endpoint
1. Get its request schema + a response example from the public docs / OpenAPI spec (§2).
2. **Request types**: add/extend a `TypedDict` in `types/filters.py` if it has nested
   filters; otherwise the method takes plain keyword args.
3. **Response model**: add a `BlitzModel` subclass in the right `types/<group>.py`,
   reusing `shared.py` models where possible (add fields as `Optional`). Export it
   from `types/__init__.py`.
4. **Resource method**: add it to the **async** class only in
   `resources/_async/<group>.py`, calling
   `await self._client._request("POST", path, body=..., cast_to=..., timeout=timeout)` with a
   `timeout: TimeoutParam = None` keyword. Use a module-level path constant and build the
   body as a plain dict literal — do **not** filter `None` yourself, `_request` already runs
   `to_jsonable` over the body and the params. Then run `uv run python scripts/gen_sync.py` to
   regenerate the sync class and commit both. (Never hand-edit `resources/_sync/`.)
5. **Tests**: add a deserialization test (`tests/test_models.py` + payload in
   `tests/data.py`) and a request/response test (`tests/resources/test_endpoints.py`),
   covering sync and async.
6. Run all checks (§8). Use a `feat:` commit.

### Update a response model when the API adds fields
Add the typed field (Optional) to the model. Until then, `extra="allow"` already keeps
the data reachable via `model.model_extra`, so this is non-breaking and non-urgent.

### Bump dependencies / Python floor
Edit `pyproject.toml` (`dependencies` / `requires-python` / classifiers + the matrix
in `ci.yml`), `uv lock`, run checks. Note mypy is `2.x` and pydantic `2.x`.

### Cut a release
Just land `feat:`/`fix:` PRs to `main`; merge the Release PR release-please opens. For
the very first `0.1.0`, see the first-release note in `CONTRIBUTING.md`.

---

## 11. Known limitations / future work

- No streaming and no built-in response caching. (Per-call `timeout=` IS supported.)
- Rate limiter does not auto-detect the per-key limit from `key-info` (defaults to 5 rps,
  the free-trial limit; Start is 10, Scale 25, legacy plans 50).
- Client-side rate limiting is per process: it mirrors the server's per-endpoint limit for
  one client, but multiple processes sharing an endpoint's budget can still exceed it and
  rely on the 429 retry path (see §5).
- The full OpenAPI spec is not vendored (only the de-duplicated enum value lists, cached
  from the live spec by `gen_enums.py --fetch`) — see §5.
- Response models are hand-written, not generated. The spec now *does* publish response
  `properties`, so it is a usable audit source (see the §10 playbook) — but nothing enforces
  the two stay in sync per-PR. Watch for shape changes; `extra="allow"` is the safety net.

---

## 12. Decision log

Append significant decisions here (date — decision — why) so future maintainers see
the history rather than re-litigating it.

- **2026-06-01** — Initial SDK. Pydantic v2 (responses) + TypedDict (requests); sync +
  async; release-please + PyPI OIDC; hand-written response models because the spec's
  responses are example-only; vendored enum-source.json instead of the full spec.
- **2026-06-01** — Post-review hardening (eng review). (A3) Sync client/resources are now
  **generated** from the async source via `scripts/gen_sync.py` (unasync) + a CI drift
  guard, removing the sync/async duplication while staying fully typed. (A2) Rate limiter
  switched from a token bucket to a **sliding window** to match the docs + reference client
  (no first-second 2× burst). (A1) Added `APIResponseValidationError` so malformed 2xx
  bodies stay inside `BlitzError`. (C1) Read/write timeouts are no longer retried (avoids
  double-charging billable POSTs); only connect/pool failures retry. (C2) `Retry-After` is
  parsed (delta or HTTP-date) and clamped to 120 s. (C4) Per-call `timeout=` on every
  method; `http_client`+`timeout` together now raises. Test suite 72 → 94.
- **2026-06-01** — Auto-pagination. The search methods now return auto-paging page objects
  (OpenAI/Stainless pattern — the most popular, best-DX choice): `CursorPage[T]`
  (people/companies) and `PageNumberPage[T]` (employee_finder), with `Async*` twins. Bare
  `for`/`async for` walks every page; `.auto_paging_iter(max_items=)`, `.iter_pages(max_pages=)`,
  and `.get_next_page()` round it out. Iteration lives in the gen_sync'd
  `_pagination_async.py` (→ `_pagination_sync.py`); shared state/context in
  `_pagination_base.py`. The old `PeopleSearchResponse`/`CompanySearchResponse`/
  `EmployeeFinderResponse` models were removed (safe — not yet published). gen_sync gained
  `AsyncIterator→Iterator`, `__aiter__→__iter__`, `_pagination_async→_pagination_sync` and the
  page-class renames. Test suite 94 → 105.
- **2026-06-04** — Enums are now generated from the **live** OpenAPI spec
  (`https://api.blitz-api.ai/openapi`) instead of a hand-maintained file, porting
  `blitz-api-js` PR #7 for cross-SDK parity. `gen_enums.py --fetch` walks the spec, maps each
  inlined enum to a class by its owning request property (`PROPERTY_TO_CLASS`), collapses the
  6–12 byte-identical duplicate occurrences, de-dups exact-repeat values, and rewrites both
  the committed cache `openapi/enum-source.json` (now generated, with `_source_url` +
  `spec_version` from `info.version`) and `types/enums.py`. Verified byte-identical to the
  prior output for all 7 enums (incl. the double-escaped `Women\\'s Handbag Manufacturing`);
  only cache metadata churned (`spec_version` 2.0.0→1.0.0, new `_source_url`). Kept the drift
  guard **offline** (only `--fetch` hits the network): `gen_enums.py --check` re-renders from
  the committed cache, so per-PR CI never depends on the network or breaks on an upstream
  change — refreshes land as deliberate PRs. The generator **throws** (rather than silently
  shrinking output) if a mapped enum is missing upstream or its occurrences diverge, and
  warns-and-ignores unmapped enums. The `publish` job in `release.yml` adds a **release-time
  sync gate**: it runs `--fetch` and fails if the regenerated `enums.py` differs from what's
  committed (diffing only `enums.py`, so a `spec_version`-only bump never spuriously blocks a
  release) — the only CI use of the network. Added `tests/test_gen_enums.py` (pure-function
  unit tests; no network/disk). Test suite 122 → 132.
- **2026-06-17** — Added `utils.company_department_distribution()`
  (`POST /v2/utils/company-department-distribution`). Same request shape
  as `company_employment_distribution` (one `company_linkedin_url`); the response groups
  employees by **department** (Blitz job function) instead of country, with unclassified
  employees bucketed under `"Other"` and `total_employees` summing all buckets. New models
  `DepartmentDistributionItem` / `CompanyDepartmentDistributionResponse` in `types/utils.py`
  (kept `department` as plain `str`, mirroring `EmploymentDistributionItem.country` — response
  models stay forward-compatible, not enum-bound). Added to the async source only and
  regenerated the sync class via `gen_sync.py`. Sync+async endpoint tests and a model-parse
  test added (15th endpoint).
- **2026-06-18** — Synced three endpoints to the live spec (`info.version` 1.0.0). **Find People /
  Company Search:** the shared `CompanyFilter` gained six funding/HQ fields —
  `total_funding` / `last_funding_amount` / `last_funding_year` (`RangeFilter`),
  `last_funding_type` (new `FundingTypeFilter` over the generated **`FundingType`** enum, 23
  values), `lead_investors` (`KeywordFilter`), and `hq.state` (`KeywordFilter`). `FundingType`
  was added by mapping `last_funding_type` → `FundingType` in `gen_enums.py`'s
  `PROPERTY_TO_CLASS` and running `--fetch` (8 enums now; existing seven byte-identical).
  Response models unchanged — funding is request-only, absent from the people/company examples.
  **Distribution endpoints (breaking):** the API moved both off the `Utilities` tag to
  `Company Enrichment` and renamed them, so they were relocated `client.utils.*` →
  `client.enrichment.*` and renamed `company_employment_distribution` →
  `company_distribution_by_country` (`POST /v2/enrichment/company-distribution-by-country`) and
  `company_department_distribution` → `company_distribution_by_department`
  (`POST /v2/enrichment/company-distribution-by-department`); the old `/v2/utils/company-*`
  paths are gone from the spec. Response models moved `types/utils.py` → `types/enrichment.py`
  and the country pair was renamed for parity (`EmploymentDistributionItem` →
  `CountryDistributionItem`, `CompanyEmploymentDistributionResponse` →
  `CompanyCountryDistributionResponse`; department pair unchanged). Country buckets are ISO
  3166-1 alpha-2 codes plus a literal `"unknown"` bucket. No deprecated shims (pre-1.0; the
  user opted into the break). Still 15 endpoints. Cross-check `blitz-api-js` for parity.
- **2026-06-19** — Renamed three public type identifiers added in 1.0.0 to be spec-faithful
  ([#17](https://github.com/api-blitz/blitz-api-py/issues/17)), a **breaking** change (`feat!`,
  major bump): the `last_funding_type` enum `FundingType` → **`LastFundingType`** (every other
  generated enum PascalCases its full field key — `job_level → JobLevel`; this was the only one
  dropping a prefix), and the two distribution responses `CompanyCountryDistributionResponse`
  / `CompanyDepartmentDistributionResponse` → **`CompanyDistributionBy{Country,Department}Response`**
  (matching the method/path word order, e.g. `company_distribution_by_country()`). The per-item
  models were renamed alongside for path consistency (`CountryDistributionItem` /
  `DepartmentDistributionItem` → `CompanyDistributionBy{Country,Department}Item`), and the
  filter aliases followed (`FundingTypeFilter`/`FundingTypeValue` → `LastFundingType*`). The
  **wire surface is unchanged** — method names, request/response keys (`last_funding_type`,
  `distribution`, …), and enum values are byte-identical; only the PascalCase identifiers moved.
  Enum regenerated via `gen_enums.py --fetch` (cache key + class, values byte-identical); sync
  resource regenerated via `gen_sync.py`. Note: at the time of this change `blitz-api-js@main`
  had *not yet* implemented funding filters or the distribution endpoints (its enums ended at
  `JobLevel`, `enrichment.ts` at `LinkedinToDomainResponse`), so issue #17's "JS already uses
  these names" was aspirational — these are the names JS should adopt when it catches up.
- **2026-07-23** — Added the Job Search endpoints (now 17). **(1)** New `client.jobs` namespace
  (its own OpenAPI tag → its own `resources/_async/jobs.py`, sync twin generated) with
  `jobs.search()` → `POST /v2/jobs/search` and `jobs.company()` → `POST /v2/jobs/company`. Both
  return `CursorPage[Job]` through the existing paginator, inheriting the null-cursor stop and
  the non-advancing-cursor guard; server-side cap is 5,000 jobs/query, 50/page. `jobs.company()`
  requires `company_linkedin_url` (keyword-only, no default) — the API 422s without it. New `Job`
  model in `types/jobs.py` reuses the shared `Location`. **(2)** Three enums added to
  `PROPERTY_TO_CLASS`: `seniority`→`Seniority`, `employment_type`→`EmploymentType`,
  `work_arrangement`→`WorkArrangement`. `company.size` maps onto the **existing** `EmployeeRange`
  class (byte-identical buckets); two properties sharing one class name collapse to a single
  output key (regeneration is a pure append). If upstream forks them, the divergence check
  raises and names both spec paths. `job.field` is left unmapped — free-form upstream, never an
  enum. **(3)** **Breaking**: `PeopleLocationFilter.city` went from `list[str]` to `KeywordFilter`
  (`{include, exclude}`), matching the live spec. No README sample or test exercised it, so
  nothing else failed — hence the explicit call-out. **(4)** `JobCompanyFilter` cannot reuse
  `CompanyFilter`: its `hq.country_code` is an include/exclude object (not `list[str]`), it has no
  `continent`/`sales_region`, and `size` is include-only. `is_agency` is a plain `bool`, not
  `bool | None`: it is a nested key in the `total=False` `JobCompanyFilter`, so the spec's
  tri-state "both" is expressed by omitting it (and a nested `None` would anyway be stripped by
  the recursive `to_jsonable`; `jobs.py`'s `_drop_none` only filters the top-level kwargs —
  *that helper was deleted as redundant on 2026-09-22, see below*).
  `blitz-api-js` carries the identical jobs surface — cross-check it for parity when changing jobs.
- **2026-07-23** — Closed parity gaps found by auditing against the live spec (source of
  truth) field-by-field; applied identically in `blitz-api-js`.
  **(1)** `KeyInfo`'s balance field (now `records_remaining`) and `max_requests_per_seconds` widened to
  `float | Literal["unlimited"]` — the API returns the literal `"unlimited"` on unlimited plans,
  which a number-only model **rejected** (`ValidationError`). Both use `float` to match the spec's
  `number` (an `int` would reject a fractional rate JS accepts). **(2)** `Education.school` →
  **`school_name`** + added `field_of_study`: the server always emits `school_name`, so the old typed
  `school` field never populated (value survived only via `model_extra`). Shared model → every
  Person-returning endpoint benefits. **(3)** `DomainToLinkedinResponse` gained `company_name` +
  `other[]` (new `DomainToLinkedinMatch`). **(4)** Request-side: `PeopleFilter.linkedin_url` and a
  `profile_min_connections` kwarg on `waterfall_icp` (both in the spec, previously unexpressible).
  **(5)** `CascadeTier.location`/`include_headline_search` → `NotRequired` (spec requires only
  `include_title`); `current_date`'s `region` made optional (spec default). `current_date` sends an
  empty body when `region` omitted. Async edits regenerated to sync via `gen_sync.py`.
  `CompanyFilter.linkedin_url` is a documented superset field (applies on `search.people` only)
  — *superseded 2026-09-22: it moved to the new `PeopleCompanyFilter`; see the entry below*.
- **2026-08-13** — Added `company.tam_by_jobs()` (`POST /v2/company/tam-by-jobs`, new
  `client.company` namespace, cursor-paginated → `CursorPage[TamByJobsMatch]`; the streamed item
  is a `{company, matched_jobs}` match reusing the shared `Company`, and the envelope carries **no**
  `total_results`; `min_per_company` lives on a standalone `TamJobFilter` TypedDict so the shared
  `JobFilter` stays clean — *`TamJobFilter` now extends `JobFilter`; see the second 2026-09-15
  entry below* — and `company` reuses `JobCompanyFilter`) and the public `changelog.list()`
  (`GET /changelog/`, new `client.changelog` namespace; not paginated; returns a plain
  `list[ChangelogEntry]`, `type` a loose `str`). Two transport changes: **(1)** the SDK's first GET
  query params — a trailing `params` kwarg on `_request` / `build_url` (rate limiter still keyed on
  the base path). **(2)** the changelog response is a top-level JSON array, so it is modelled as a
  pydantic `RootModel[list[ChangelogEntry]]` (`ChangelogResponse`) and unwrapped to `.root`; this
  widened `_base_client`'s `ResponseT` bound from `BlitzModel` to `BaseModel`. Fixed the enum
  generator to skip the `responses` subtree — the live spec's changelog response `type` enum
  otherwise mapped onto `CompanyType` (`PROPERTY_TO_CLASS["type"]`) and broke `--fetch`. Mirrored
  1:1 in `blitz-api-js`.
- **2026-09-02** — Pulled the live spec's 2026-08-31 / 09-01 changes (verified against
  `GET /changelog/`). **(1)** `KeyInfo`'s balance field renamed to **`records_remaining`** — a hard
  rename, no alias, matching the API's own breaking rename and the repo's spec-faithful
  precedent (v2.0.0). **(2)** Added the `fair_usage` envelope on every response via a new
  `BlitzResponse` base (see §5), including on the page classes and on `APIStatusError`
  (`402` carries it). The API's usage-header rename to `x-records-*` in the same API release
  needed no change: the SDK never read those headers. Enums re-fetched — no taxonomy drift.
  Mirror all of this in `blitz-api-js`, which is still on the pre-rename surface.
- **2026-09-02** — Finished the vocabulary half of the rename above: the SDK's data model
  already spoke in records while its prose still used the API's retired billing noun. Verified
  against the live spec, which is now uniformly records-worded (`Cost: 1 record per result`,
  `Cost: 0 records`, "Records left on the plan after this request", "When the record balance
  resets"). **(1)** The `402` exception class is now **`InsufficientRecordsError`**, with the old
  name kept as a **deprecated alias** — so this ships as a *minor*, not the major the field
  rename above took. The alias is a genuine runtime alias behind a `TYPE_CHECKING` split
  (`_exceptions.py`, bottom): the client raises `InsufficientRecordsError`, so declaring the old
  name a *subclass* would stop `except` on it from catching — the one mistake that would defeat
  the whole exercise. `tests/test_exceptions.py` pins the identity for that reason. The
  `TYPE_CHECKING` branch carries PEP 702 `@deprecated` (via `typing_extensions`, already a dep)
  for the migration signal; **note the cost**: pyright defaults `reportDeprecated` to `error`
  under `strict`, so pyright-strict users see a hard error on the old name where they saw
  nothing before, and our own three deliberate references need
  `# pyright: ignore[reportDeprecated]`. mypy is silent unless you pass
  `--enable-error-code=deprecated` — a useful audit (`uv run mypy --enable-error-code=deprecated`
  should flag only those three). Removal scheduled for **3.0.0** — *done in 4.0.0, see the 2026-09-16 entry below; 3.0.0 shipped without it.* **(2)** All billing prose
  realigned to the spec's wording (`bills 1 record per result returned`, `costs no records`,
  `record balance`) across the async resources, `_pagination_async.py`, the README, and this
  file; sync twins regenerated via `gen_sync.py`. The README stays on the current surface only —
  the deprecation lives in the class docstring, here, and the changelog. **(3)** The retired noun
  therefore survives at exactly three deliberate places: the alias definition and its re-export,
  the compat test, and `Industry.CREDIT_INTERMEDIATION` (`"Credit Intermediation"`) — a LinkedIn
  taxonomy value from the spec, not billing terminology, in a generated file. Not yet mirrored in
  `blitz-api-js`, which still exports only the old `402` class name.
- **2026-09-15** — Synced the live spec + `GET /changelog/` (2026-09-11 and 2026-09-15
  releases). **Two new endpoints (19 → 21).** `enrichment.person()`
  (`POST /v2/enrichment/person`) takes a `person_linkedin_url` and returns the whole career
  — new `PersonEnrichmentResponse`, reusing the shared `Person`. `company.tam_by_people()`
  (`POST /v2/company/tam-by-people`) is the headcount twin of `tam_by_jobs`: same
  `CompanyFilter` firmographics plus a persona, returning the distinct employing companies
  cursor-paginated as `CursorPage[TamByPeopleMatch]` (`{company, matched_people}`, and like
  TAM-by-jobs **no** `total_results`). Its people criteria live in a standalone
  `TamPeopleFilter` (the flat-`TypedDict` convention, mirroring `TamJobFilter`) because they
  are *not* `PeopleFilter`: this endpoint has `min_per_company` **and** still honours
  `linkedin_url`. — *Reversed the same day: `TamPeopleFilter` now extends `PeopleFilter`; see
  the second 2026-09-15 entry below.* **Breaking response changes.** (1) `Education.field_of_study` **removed** —
  the API folded it into `degree`; hard removal, no alias, matching the v2.0.0
  `remaining_credits` precedent (and `extra="allow"` keeps any stray value reachable).
  (2) `PeopleFilter.linkedin_url` **removed** — `/v2/search/people` stopped honouring it on
  2026-09-11 and now *silently ignores* it, which is worse than a 422: you get results for
  your other criteria and never notice. Dropping the key makes the type checker say so, and
  the docstring points at `tam_by_people` as the endpoint that still accepts it.
  **Additive response fields**: `Location.postal_code`/`street_address`,
  `Experience.job_contract_type`/`job_work_arrangement`. — *This entry also added
  `Company.slogan`/`revenue`/`employee_growth` and an `EmployeeGrowth` model; none of the
  three exist in the API. Reverted 2026-09-22, see the entry below.*
  `Person.profile_picture_url` is kept
  though the API now always sends `null` — the key is still in the spec, and removing it
  would turn a silent `None` into an `AttributeError` for nothing. **Robustness:**
  `changelog.py`'s private `null → []` validator was promoted to
  `_models.null_list_to_empty` and applied to `Person.experiences/education/skills/
  certifications` — a bare `list[T] = []` field *rejected* `null`, so this was a latent
  `ValidationError` on a sparse profile. No SDK change needed for the rest of the release: the 50-entry filter-list
  cap and the 10-tier cascade cap are documented in `filters.py` but not pre-validated
  (advisory, like the enum typing); `null`-means-omitted on request bodies is already how
  `to_jsonable` behaves; and unlimited `records_remaining` landed in 3.0.0. Enums
  re-fetched — no taxonomy drift (spec `info.version` still 1.0.0). Mirror all of this in
  `blitz-api-js`.
- **2026-09-15** — Code-quality pass over the sync above; behaviour unchanged, 184 tests
  still green. **(1)** The `null → []` coercion moved from a `field_validator("a", "b", …)`
  on each model to `_models.BlitzList[T]`, an `Annotated[list[T], BeforeValidator(...)]`
  used as the field annotation. The validator form names its fields as strings, so adding a
  nullable list field silently skips the coercion unless you also edit a tuple elsewhere in
  the class; the type form cannot be got wrong. Removed the two `_empty_*` class attributes
  from `shared.py` and the one in `changelog.py`. **(2)** `TamJobFilter` / `TamPeopleFilter`
  now extend `JobFilter` / `PeopleFilter` instead of restating every field. The old
  flat-`TypedDict` convention's rationale was incorrect (inheriting cannot add a key to the
  parent), and both forms were measured identical under mypy *and* pyright — same resolved
  keys, same required/optional split, same accept/reject on every call-site shape. The copy
  bought nothing and guaranteed eventual drift between types the API documents as taking the
  same input. Net: 13 duplicated field declarations deleted. See §5 for the full measurement.
- **2026-09-16** — Re-pulled the live spec: two upstream changes, both request-side.
  **(1)** `Industry` gained a 535th value, **`Unknown`**, appended at the end of the
  taxonomy — a bucket matching companies with no industry on file, additive in `include`
  and subtractive in `exclude`. *Widened on 2026-09-17 to also match records with no company
  at all, per endpoint; see the 2026-09-22 entry below.* Regenerated via `gen_enums.py
  --fetch` (one added member,
  one cache line; every other value byte-identical). The semantics are documented on
  `IndustryFilter`, not on the enum, because they are a property of how the filter reads
  the value. It closes a real gap: before it, reaching those companies meant listing every
  *other* industry in `exclude`, which the 50-entry cap made impossible. **(2)** A
  `RangeFilter` with `min` above `max` now returns `422` naming the field (previously
  accepted — no results, or a `500` on `company.revenue`); `max: 0` still means no upper
  bound. Documented on `RangeFilter`; deliberately **not** pre-validated, consistent with
  the 50-entry cap and the advisory enum typing. Also noted: the spec's
  `phone-to-person` request *example* changed (`+1234567890` → `+123456789`) — example
  only, no schema or SDK impact. No response-shape changes; all three audits still clean.
- **2026-09-16** — Removed the deprecated **`InsufficientCreditsError`** alias, closing out
  the schedule set when it was deprecated on 2026-09-02. It was marked for removal in
  3.0.0 but survived that release, so it went in the next major instead of drifting
  further. Gone from `_exceptions.py` (the whole `TYPE_CHECKING`/`else` split, and with it
  the last use of `typing_extensions.deprecated` and the three
  `# pyright: ignore[reportDeprecated]` suppressions), from the `blitz_api` re-export and
  `__all__`, and from the compat test — which is **replaced, not deleted**, by
  `test_insufficient_credits_alias_is_gone`, asserting the name is absent from both the
  module and `__all__` so it cannot be reintroduced by accident. `uv run mypy
  --enable-error-code=deprecated` is now clean, where it previously flagged the three
  deliberate references. The `402` class is `InsufficientRecordsError`, as it has been
  since 2.3. Verified against `GET /changelog/` in the same pass: still 28 entries, nothing
  newer than the two 2026-09-16 changes already applied, so the SDK is current with the API.
  — *Superseded on 2026-09-22: the changelog now has 30 entries; see the entry below.*
- **2026-09-22** — Code-quality pass over the whole 2026-09-11 → 2026-09-16 sync, plus two
  upstream entries that landed after it. Behaviour-preserving except where noted; 186 tests
  green, both type checkers and both drift guards clean.
  **(1) Deleted the `_drop_none` layer.** `_base_client.to_jsonable` already resolves enums
  and strips `None` *recursively*, and `_request` runs it on every body — so the per-resource
  `_drop_none` helpers in `search.py` / `jobs.py` / `company.py` (and `search.py`'s
  `_employee_finder_body`, which existed only to forward nine kwargs into one) were no-ops.
  Resources now build plain dict literals. The one real case was `changelog.py`, whose
  `_drop_none` filtered *query params* — those bypass `to_jsonable`, and httpx renders
  `days=None` as `days=`. Fixed at the canonical layer instead: `_request` now runs
  `to_jsonable` over `params` too, so the rule is uniform ("the client strips `None`;
  resources never filter") and the last copy could go. Net **−72 lines** across async + sync.
  Pinned by `test_changelog_list_drops_only_the_unset_query_param` — the mixed
  set/unset case, which the pre-existing both-unset test could not catch.
  **(2) `Company.specialties` → `BlitzList[str]`.** The spec types it `array | null`, so it
  was the one nullable list still spelled `list[str] | None = None`. **Minor breaking
  change** for anyone branching on `specialties is None`: it is now `[]`. Audited every
  array field in the live spec — this was the only mismatch, so the `BlitzList` rule is
  now exhaustive (recorded in §5 and on the alias itself).
  **(3) `Unknown` widened upstream (changelog 2026-09-17).** It now also matches records with
  *no company attached* — people on `search.people` / `tam_by_people`, job postings on
  `jobs.search` / `tam_by_jobs`; `search.companies` keeps the narrow meaning. Confirmed in the
  live spec's own per-endpoint filter descriptions. `IndustryFilter`'s docstring stated only
  the narrow `search.companies` meaning while being shared by `CompanyFilter` *and*
  `JobCompanyFilter`, i.e. all five endpoints — it now splits the three cases out.
  **(4) `experiences[]` on `search.people`: upstream contradicts itself — do not "fix" this
  without checking.** The changelog entry of **2026-09-21** says `/v2/search/people` now
  returns *only the position that matched*, reverting the 2026-09-15 "whole career" change.
  But the docs still say the whole career, in four places including the generated
  `api-reference/people-search/find-people` page, and the spec description says nothing either
  way. Rather than encode a fact two upstream sources disagree on, the SDK now asserts
  neither: `Person.experiences` documents the conflict and points at `job_is_current`, and the
  README comment and model test were reworded to stop claiming a count. `enrichment.person`'s
  "whole career" wording is **untouched** — that endpoint is uncontested.
  **Re-verified 2026-09-22 (issue #30): the contradiction is still live, and sharper than it
  looked.** `docs.blitz-api.ai/api-reference/people-search/find-people.md` does not merely
  omit the change — it explicitly negates it, twice: "Every result carries the person's full
  position history in `experiences[]`, in profile order, *not just the position that matched
  your filters*." The live spec still says nothing either way (the `experiences` schema on the
  `/v2/search/people` response carries no `description`), so there is no tiebreaker. So the
  SDK keeps asserting neither, and issue #30's suggestion to "tighten `Person.experiences` now
  that 2026-09-21 is the later statement" was **deliberately not taken** — being later does not
  beat being explicitly denied by the reference, and this repo has already been burned once by
  encoding a plausible-but-unsourced fact (see (6) below). What #30 asked for that *is*
  unambiguous shipped instead: the README now routes a reader who needs the whole career to
  `enrichment.person`, which is correct under either reading. **Still an open question for the
  API owner; resolve and then state it plainly.** — *Settled 2026-10-26 by the API code; see
  that entry below.* Note `blitz-api-js` **does** assert the narrow
  side in its README (PR #23) — a live divergence, filed as an issue on that repo.
  **(5) Smaller fixes.** `TamJobFilter`/`TamPeopleFilter` docstrings claimed inheritance makes
  `jobs.search` / `search.people` "keep rejecting" the extra keys — true for dict literals
  only, as §5's own measurement already records; the clause now says so. The
  `field_of_study` test asserted `not hasattr(...)`, which under `extra="allow"` passes merely
  because the fixture omits the key (and would fail the day the API sent a stray one); it now
  asserts `"field_of_study" not in Education.model_fields`. `tests/data.py` grew 17 hand-copied
  page envelopes, so cursor/page-number envelopes now come from `data.cursor_page()` /
  `data.number_page()` — which turns "this endpoint reports no `total_results`" from a silent
  omission plus a prose comment into a visible argument.
  **(6) Removed `Company.slogan`/`revenue`/`employee_growth` and the `EmployeeGrowth`
  model — the API has no such fields.** They were added by the 2026-09-15 sync entry above.
  Re-audited against all four upstream sources: the live spec types the company object with
  exactly fourteen keys on *both* `/v2/search/companies` and `/v2/enrichment/company`
  (`linkedin_url, linkedin_id, name, about, specialties, industry, type, size,
  employees_on_linkedin, followers, founded_year, hq, domain, website`); `slogan` and
  `employee_growth` occur zero times in the live spec, in the docs-site mirror, in the
  published docs, and across all 30 `GET /changelog/` entries; `revenue` occurs only
  request-side, as the `RangeFilter` on `CompanyFilter` that was already modelled. Left in
  place they would have read `None`/`[]` on every response forever, and `EmployeeGrowth` —
  re-exported from `blitz_api.types` — could only have come off in another major. The tests
  did not catch it because `tests/data.py`'s own `_COMPANY` fixture supplied the three keys.
  **Lesson: a hand-written response field must be traceable to the live spec, not to a
  plausible-looking fixture** — the §10 playbook's audit step is what would have caught this.
  **(7) Full mechanical audit of every model against the live spec.** Prompted by (6):
  walked all 21 paths, comparing each request-filter `TypedDict` and each response model
  against its schema recursively, treating the superset convention correctly (a key is a
  defect only if it appears at *no* site for that type). **60 of 61 types match the spec
  exactly** — same key sets, nothing missing, nothing invented. The single exception is
  `HQ`, whose `postcode`/`street` appear nowhere in the spec (§7). Worth knowing for next
  time: every response object schema is `additionalProperties: false`, so this audit is
  decisive rather than suggestive, and it is cheap to re-run — the throwaway script just
  walks `properties` against `model_fields` / `get_type_hints`.
  **(8) `PeopleCompanyFilter` split out of `CompanyFilter` (issue #25) — BREAKING.**
  Closes the last request-side divergence with JS (see the resolved item 2 below). The live
  spec declares `company.linkedin_url` on `/v2/search/people` and `/v2/company/tam-by-people`
  but not `/v2/search/companies`; because request schemas carry no `additionalProperties:
  false`, `search.companies` accepted the key and silently returned results for the caller's
  *other* criteria. `CompanyFilter` is now the bare shared firmographic set,
  `PeopleCompanyFilter(CompanyFilter)` adds `linkedin_url`, and the two people-side methods
  take the subclass. Exported from `blitz_api` and `blitz_api.types`; pinned by the new
  `tests/test_filters.py`, which also guards the pre-existing `PeopleFilter`/`TamPeopleFilter`
  split against regressing the same way.

  **Mirrored in `blitz-api-js` by [PR #23](https://github.com/api-blitz/blitz-api-js/pull/23)**
  (`sync-sdk-with-openapi-spec`, open alongside this one) — not a prose-only follow-up. It
  lands **(1)**, **(2)**, **(3)**, **(5)** and **(6)**, and re-runs **(7)**: the JS `Company`
  had picked up the same three phantom fields (removed there too) and its `HQ` keeps
  `postcode`/`street` on the same reasoning as §7. Land the two together; until both merge,
  `blitz-api-js@main` still exposes `PeopleFilter.linkedin_url` and `Education.field_of_study`.

  **Two deliberate divergences to resolve before merging** — the SDKs disagree, so one side
  is wrong:

  1. **`Company.specialties`.** Both PRs cite the same spec fact (`array | null`) and draw
     opposite conclusions: this PR coerces `null` → `[]` (making the `BlitzList` rule
     exhaustive), while JS pins `specialties` as the *one* list that stays `null`, with a test
     asserting `toBeNull()` and a documented carve-out ("use plain `.nullish()` only for a list
     the API documents as genuinely nullable"). Pick one convention and apply it to both.
  2. ~~**`CompanyFilter.linkedin_url` (this SDK is the stale one).**~~ **Resolved 2026-09-22
     (issue #25) — the split is now ported, so the two SDKs agree.** The live spec has
     `linkedin_url` on the company filter of `/v2/search/people` and `/v2/company/tam-by-people`
     but **not** `/v2/search/companies` (re-verified against the live spec); request schemas are
     open, so `search.companies` accepts and silently ignores it — the worst failure mode. This
     SDK now matches JS PR #23: `PeopleCompanyFilter(CompanyFilter)` carries `linkedin_url`, and
     `search.people` / `company.tam_by_people` take it while `search.companies` stays on the bare
     `CompanyFilter`. Same shape as the `TamPeopleFilter`/`PeopleFilter` split, and the structural
     `TypedDict` assignability caveat from `TamJobFilter` applies verbatim: it rejects a *dict
     literal* carrying the key, not a *declared* `PeopleCompanyFilter` variable. Pinned by
     `tests/test_filters.py`.
- **2026-10-15** — Synced the 2026-09-28 and 2026-10-14 API releases (changelog 30 → 39
  entries; the SDK had last synced on 2026-09-22). Request-side audit against the live spec found
  exactly the 2026-10-14 additions and nothing else; response-side found only `found` on the
  two distribution responses.
  **(1) Where the job-scope flags live is per route — and `is_recent_hire` has moved twice in two
  days; read this before touching it.** `is_recent_hire` first shipped nested in `people` on
  `search.people` / `tam_by_people`, with `include_active_jobs` / `include_past_jobs` top-level
  on `search.people` and `search.waterfall_icp`. The API owner then moved `is_recent_hire` to the
  root (the spec was republished that way), and on 2026-10-15 moved everything again: all three
  flags are now keys of the **`people` object** on `search.people`, `is_recent_hire` is a key of
  `people` on `tam_by_people`, and on `search.waterfall_icp` all three are keys of **each
  `cascade` tier** (so a cascade can try recent hires first and fall back to everyone).
  `search.employee_finder` and both `enrichment.company_distribution_by_*` keep
  `is_recent_hire` as a top-level argument. Since 2026-09-28 the API rejects unknown fields at
  any depth with a `422`, so placement is load-bearing; `tests/test_filters.py` pins it from
  both sides (keys exist on `PeopleFilter` / `CascadeTier`; they are not parameters of the
  methods that nest them). The flags were unreleased each time they moved, so none of this is a
  breaking change against 4.0.0. The SDK was built to the owner's stated target before the
  spec caught up; the live spec and the 2026-10-14 changelog entry were then republished to
  match, and a full request/response audit of all 20 routes against it came back clean
  (re-verified 2026-10-15).
  **(2) Past-job search**: `include_active_jobs` / `include_past_jobs` (server defaults `True` /
  `False`), plain `bool` keys so an unset flag is omitted; `False` is a real value and is sent.
  Both `False` is a `422`, documented and not pre-validated (same posture as the 50-entry cap).
  **They are `search.people`-only:** the republished spec gives `tam-by-people`'s `people`
  object `is_recent_hire` but *not* these two, and the shared `people` objects otherwise differ
  only by `tam-by-people`'s `linkedin_url` / `min_per_company`. So they live on
  `SearchPeopleFilter(PeopleFilter)`, not on the shared `PeopleFilter` that `TamPeopleFilter`
  extends — otherwise `TamPeopleFilter` would offer two keys the endpoint rejects with a `422`.
  `search.people` takes `SearchPeopleFilter | PeopleFilter`, **not** the bare child, for the
  same structural-assignability reason as `education` (§12, PR #33 review): a declared
  `PeopleFilter` variable is not assignable to a `TypedDict` that adds optional keys, so
  narrowing the parameter would break every caller that reuses one. Pinned by
  `test_search_people_accepts_every_declared_people_filter_variable`, which fails under
  mypy/pyright if it regresses.
  **(3) `company.mx.provider`** (`MxFilter` / `MxProviderFilter` on the
  shared `CompanyFilter`, so `search.companies`, `search.people` and `company.tam_by_people`
  all get it; not on `JobCompanyFilter`, which the spec doesn't declare it on). The 66-value
  provider list is a generated enum, `MxProvider`: `gen_enums.py` maps it by the bare owning
  property `provider`, which is the only `provider` key in the spec — if another ever appears
  with a different value list, the divergence check raises. `MxProvider.ANY` is a sentinel
  (every provider), not a provider; documented on `MxProviderFilter`, like `Industry.UNKNOWN`.
  **(4) `people.education.start_year` / `end_year`**: `PeopleEducationFilter` extends
  `KeywordFilter` (extend, don't restate) and types the years as `RangeFilter`, matching the
  `founded_year` / `last_funding_year` precedent even though the spec types them `integer`
  0–2100. The field is `PeopleEducationFilter | KeywordFilter`, **not** the bare child: a
  declared `KeywordFilter` variable is not assignable to a `TypedDict` that adds optional keys
  (structural assignability — those keys could hold anything), so narrowing it would have
  silently broken every caller that reused a typed `KeywordFilter`. Found in review of PR #33;
  pinned by `tests/test_filters.py`, which fails under mypy/pyright if it regresses. This is
  the *opposite* direction to the `Tam*Filter` measurement in §5 (child where parent is
  expected, which is accepted). **(5) `found`** added to both distribution responses (changelog 2026-09-28: `false`
  and zero records when the company is unknown or has no current employees); the country
  endpoint now counts people, not jobs (2026-10-14) — docstring only. **(6) `[brackets]`
  exact match (changelog 2026-10-15)** on `job.title` (`jobs.search`, `jobs.company`,
  `tam_by_jobs`) and `company.hq.city` / `state` (`jobs.search`, `tam_by_jobs` only): no schema
  change, so the filters stay plain `KeywordFilter` and the string passes through untouched —
  documented on `JobFilter` / `JobCompanyHQFilter` and pinned by a verbatim-pass-through test.
  **(7) Full re-audit, and which SDK-only keys are deliberate.** Re-ran the request *and*
  response comparison over all 20 JSON routes against a fresh spec: zero request differences;
  every response difference is an SDK-only key, all of them deliberate — the `Location`
  per-site extras and `HQ.postcode`/`street` (both recorded in §7) and `total_results` on the
  two TAM builders (§10). `HQ.postcode`/`street` were weighed for removal as a `feat!:` and
  deliberately **kept** (§7), so this release stays a minor.
  **(8) `mx` on `enrichment.company` and `enrichment.email` (changelog 2026-10-15, later the
  same day).** Re-pulled the spec: one new entry, and the audit found *two* response changes
  though the changelog names one. `company.mx` on `enrichment.company` is documented;
  `mx` on `enrichment.email` — at the top level **and** on every `all_emails[]` item, all
  `required`, all nullable — is in the spec only. Added `MxRecord` (`priority`, `host`; both
  `Optional` like every response field) and `mx: list[MxRecord] | None` on `Company`,
  `EmailEnrichmentResponse` and `EmailMatch`. **Not a `BlitzList`**: `null` ("no data yet" /
  "not resolved") and `[]` ("takes no mail") are different answers, so the field is the one
  deliberate exception to the §5 rule. Fixtures use the spec's own example
  (`priority 1`, `aspmx.l.google.com`) and keep the shared `_COMPANY` mx-free. **No SDK change
  needed** for the other 2026-09-28 entries: the unknown-field `422` is server-side, the new
  `422` body shape (`errors[]`) is not read (`_make_status_error` takes only `message` /
  `error`, and `body` is passed through untouched), and the cost change is billing-side.
  Mirror all of this in `blitz-api-js`.
- **2026-10-26** — Synced to the API code and the 2026-10-20 changelog entry.
  **(1) `CascadeTier.location` is `PeopleLocationFilter | list[str]`.** Since 2026-10-20 a
  tier's `location` is the `people.location` object of `search.people`, each list capped at 10;
  the bare list of country codes is the legacy form, still accepted, so it stays in the union
  rather than breaking existing callers. Same type in `blitz-api-js`.
  **(2) `experiences[]` on the searches is settled by the code**, closing the open question of
  2026-09-22 (4): `search.people`, `search.employee_finder` and `search.waterfall_icp` each
  pass one job per person, the one that matched, and `headline` is built from it.
  **(3) Docs only:** the rate limit is per plan and per account (§2); the `422` body's
  `errors[]` and the `423` locked-account response are documented in the README rather than
  given their own exception classes; `company_distribution_by_department` counts current jobs,
  not people.
- **2026-11-17** — Re-pulled the live spec for the enums only. `Industry` gained
  **`Artificial Intelligence`**, in its alphabetical place, which gives 536 members with the
  `Unknown` bucket still last. The changelog entry of 2026-11-17 announces it:
  `company.industry` accepts the value, which returned a `422` before. Regenerated via
  `gen_enums.py --fetch` (one added member, one cache line; the other 11 enums are
  byte-identical). The release `publish` job fetches the live spec and fails on a stale
  `enums.py`, so this had to land before the next release. Same change in `blitz-api-js`.
- **2026-11-17** — Synced the 2026-10-27 and 2026-11-09 changelog entries against the live
  spec. **(1) `search.employee_finder` takes `job_title` and `job_description`**, both plain
  `KeywordFilter` keyword arguments (`include` up to 50 phrases; `job_description`'s
  `exclude` up to 20). They apply to the person's current job at the company, the same job as
  `job_level`, `job_function` and `is_recent_hire`; `[brackets]` give an exact match on
  `job_title` only. No new type: the spec gives both objects exactly `include` / `exclude`,
  and `PeopleJobTitleFilter` would offer `include_linkedin_headline`, which this endpoint
  rejects with a `422`. **(2) `Experience.job_duration_months`** (`int | None`; the spec
  types it `number | null` and requires it on all six person-returning endpoints): the months
  in the position, start and end months both counted, `None` when `job_start_date` is missing
  or a past position has no `job_end_date`. Additive on the shared model. Same names and
  types in `blitz-api-js`. **Not in this change:** the three 2026-10-26 changelog entries
  (`people.job_description` on `search.people` / `tam_by_people`, `company.mx` on
  `jobs.search` / `tam_by_jobs`, and `revenue_range` on companies) are still to sync in both
  SDKs.
- **2026-11-18** — Synced the 2026-11-17 changelog entries and the three 2026-10-26 entries
  against the live spec. **(1) Geo filters take `include` / `exclude`.** `country_code`,
  `continent` and `sales_region` on `CompanyHQFilter` and `PeopleLocationFilter` (so also in a
  waterfall tier's `location`) are `CountryCodeFilter | list[str]`,
  `ContinentFilter | list[ContinentValue]` and `SalesRegionFilter | list[SalesRegionValue]`.
  The plain list stays on the union because the changelog says a list is still read as
  `include`, though the spec now shows only the object: the same choice as
  `CascadeTier.location`. Existing calls keep type-checking. `search.employee_finder` keeps
  its plain list arguments (it has no `exclude`). **(2) Country codes have two letters** on
  the people, company, waterfall and employee-finder filters: `UK` is read as `GB`, `WORLD`
  in the codes to keep means every country, and any other length is a `422`. Documented, not
  pre-validated, in line with the rest of the filter surface. **(3) `fair_usage` on errors.**
  Every JSON error body carries it, with only `records_used` and `request_id` always set.
  `FairUsage` already has every field optional and `_parse_fair_usage` already reads any
  error body, so this is docstrings plus a test. **(4) 2026-10-26:**
  `PeopleFilter.job_description` (`KeywordFilter`, on the shared filter because both
  `search.people` and `company.tam_by_people` take it; `exclude` up to 20),
  `JobCompanyFilter.mx` (`jobs.search` and `company.tam_by_jobs`; `jobs.company` has no
  `company` object), and `Company.revenue_range` (`str | None`, on all four
  company-returning endpoints). **(5) No change for `Accept-Encoding`:** `httpx` negotiates
  the response compression. Same names and types in `blitz-api-js`.
- **2026-11-23** — Added `feedback.send()` (`POST /v2/feedback`, changelog 2026-11-20), in a
  new `client.feedback` namespace: the spec gives it its own `Feedback` tag, so its own
  module (`resources/_async/feedback.py`, sync generated; `gen_sync.py` gained the
  `AsyncFeedbackResource` rename and the file pair). The path has one segment, so the method
  name comes from the spec summary "Send Feedback", the same way `/changelog/` became
  `changelog.list()`; same name in `blitz-api-js`. **Request:** three required keyword args,
  `subject` (1–200 characters), `message` (1–4,000) and `contact` (an email address, up to
  200); no `TypedDict`, since the body has no nested filters (the §10 playbook, like
  `email_to_person`). The spec closes the object. The limits and the email format are
  documented, not enforced, so the server's `422` stays the one source of truth. Costs 0
  records, and every API key can call it, whatever routes the key has access to.
  **Response:** `FeedbackResponse` `{success, message}`, a confirmation with no ticket id and
  no reply. **It subclasses `BlitzModel`, not `BlitzResponse`:** the spec's `200` schema is
  closed and lists only those two keys, the only `/v2` success body without `fair_usage`
  (its `401` and `429` bodies carry it as usual, so `APIStatusError.fair_usage` works there).
  A `fair_usage` field would promise a key the spec says cannot come back; if the API ever
  adds it, `extra="allow"` keeps it. A test pins the field set. Same model and fields in
  `blitz-api-js`. No live call was made: a call would send real feedback to the Blitz team.
- **2026-11-25** — Added `identity.person_match()` (`POST /v2/identity/person-match`) and
  `identity.company_match()` (`POST /v2/identity/company-match`), changelog 2026-11-25, in a
  new `client.identity` namespace (`resources/_async/identity.py`, sync generated;
  `gen_sync.py` gained the `AsyncIdentityResource` rename and the file pair). The namespace is
  the path group, and the method names are the path's last segment with the hyphen as an
  underscore; same names in `blitz-api-js`. **Requests:** keyword args, no `TypedDict`, since
  the bodies have no nested filters (the §10 playbook, like `feedback.send`). `person_match`
  needs `last_name` and takes `first_name`, `company_name`, `company_domain`,
  `company_linkedin_url`, `job_title` (`str | list[str]`, up to 10), `keywords` (up to 20)
  and `location`. `company_match` takes `company_name`, `company_domain`,
  `company_linkedin_url`, `keywords` and `location`, all optional; the API needs at least one
  of the first three. The spec closes both objects and types no field as nullable, so it
  matters that `to_jsonable` drops the unset `None`s (a test pins the exact body). The "at
  least one" rule and the length limits are documented, not enforced, so the server's `422`
  stays the one source of truth. **Responses:** `PersonMatchResponse` /
  `CompanyMatchResponse` (`BlitzResponse`): `status`, `match` (`None` unless `status` is
  `matched`) and `candidates` (up to 10). `status` is a loose `str` with its three values
  (`matched`, `ambiguous`, `not_found`) in the docstring, the `ChangelogEntry.type` posture,
  so a new value never breaks parsing; it is a response enum, so `gen_enums.py` (request
  properties only) does not emit it. The items are the new `PersonMatch` (`linkedin_url`,
  `full_name`, `job_title`, `company_name`, `location` as the shared `Location`,
  `confidence`, `past_experiences` of `MatchPastExperience` `{company_name, job_title}`) and
  `CompanyMatch` (`linkedin_url`, `name`, `domain`, `industry`, `size`, `location` as the
  shared `HQ`, whose six spec keys it carries, `confidence`). Cost: 1 record for `matched`
  or `ambiguous`, 0 for `not_found`. Same models and fields in `blitz-api-js`. No live call
  was made; the fixtures use the spec's property examples.
- **2026-11-27** — Added `KeyInfo.limits` (changelog 2026-11-27, "Your plan can set how many
  results a search returns across all pages"): a list of the new `SearchLimit` model (`path`,
  `max_results_per_page`, `max_results_total` as `float | Literal["unlimited"]`, since the spec
  types it `number | "unlimited"`), one entry per search endpoint, defaulting to `[]`. Same
  names in `blitz-api-js`. The same version raised the spec's `max_results` maximum on the seven
  paginated endpoints from 50 to 10000: the per-page limit is now 50 or the plan's
  `max_results_per_page`. The SDK never enforced the 50, so only the README changed; the
  server's `422` stays the one source of truth. The other 2026-11-27 entries need no SDK change:
  the TAM fix (the last page now returns a `None` cursor) only makes the cursor page stop one
  request earlier, the refund change is server side, and the MCP change is outside the SDK.
- **2026-12-03** — Added `privacy.opt_outs()` (`GET /v2/privacy/opt-outs`, changelog
  2026-12-03), in a new `client.privacy` namespace for the spec's `Privacy` tag
  (`resources/_async/privacy.py`, sync generated; `gen_sync.py` gained the pair). The method
  name is the last path segment, same name in `blitz-api-js`. It lists the people the account
  received who asked to have their data deleted or not sold or shared, removed in the last
  90 days, newest first. 0 records; every API key can call it. **Request:** query parameters
  `max_results` (1–100, default 50) and `cursor` (up to 1,000 characters). **It is the first
  paginated GET:** `_request` now binds a GET page to its query parameters instead of its
  (empty) body, and `_fetch_next` sends `_next_body()` as `params` on a GET, so the cursor
  guard and the walk are unchanged. **Response:** `CursorPage[OptOut]`; `OptOut` has `id`,
  `requested_at` (`YYYY-MM-DD`), `action` (the spec's const `delete_and_suppress`, a loose
  `str` like `ChangelogEntry.type`), and `linkedin_urls`, `email_hashes`, `phone_hashes`
  (`BlitzList[str]`). The spec's `200` schema has no `fair_usage` and no `total_results`, so
  `page.fair_usage` and `page.total_results` stay `None`. One live call returned an empty
  page; the fixtures use the spec's property examples (fictitious values).
- **2026-12-07** — Breaking: `OptOut` reads `emails` and `phones` in place of `email_hashes`
  and `phone_hashes` (API change on `GET /v2/privacy/opt-outs`). The API now gives each value
  the account received in clear: emails trimmed and in lower case, phones in E.164, or digits
  only when a number was sent without a country code. The hash fields are removed with no
  alias: this is a breaking change, released as a major version. The
  fixtures use the spec's new examples (`jane.doe@example.com`, `+33612345678`). Release as
  `feat!`, same change as `blitz-api-js`.
- **2026-12-16** — Added a `client.signal` namespace (the spec's `Signals` tag):
  `employee_growth()` (`POST /v2/signal/company-employee-growth`),
  `employee_growth_by_job_title()` (`POST /v2/signal/company-employee-growth-by-job-title`),
  `job_posting_growth()` (`POST /v2/signal/company-job-posting-growth`) and
  `job_posting_growth_by_job_title()` (`POST /v2/signal/company-job-posting-growth-by-job-title`)
  (`resources/_async/signal.py`, sync generated; `gen_sync.py` gained the
  `AsyncSignalResource` rename and the file pair). The namespace is the path group
  (`/v2/signal`), and the method names drop the `company_` prefix of the path; same names in
  `blitz-api-js`. **Requests:** keyword args, no
  `TypedDict`, since the bodies have no nested filters (the §10 playbook, like
  `identity.person_match`). `employee_growth` takes `company_linkedin_url`, `job_function`
  with the server default `All` and `country_code` with the server default `World`;
  `job_posting_growth` takes `company_linkedin_url` and `country_code`; the two
  `_by_job_title` methods take `company_linkedin_url`, `job_titles` with 1 to 50 phrases and
  `country_codes` with 1 to 50 codes and the server default `["World"]`. The spec closes the
  four objects; the caps are documented, not enforced. The country codes stay plain strings:
  the spec gives them no enum. `job_function` is the `JobFunction` enum plus `All`, so
  `gen_enums.py` drops `All` (`NO_FILTER_VALUES`) before it compares the occurrences:
  `JobFunction` keeps its 22 values, the divergence guard still covers the other values, and
  `employee_growth` adds `Literal["All"]` to its `job_function` type by hand.
  **Responses:** four `BlitzResponse` models with `found`, `company_linkedin_url`, the
  filters as the API read them (`job_function` and `country_code`, or `job_titles` and
  `country_codes`) and `months`, a `BlitzList` of the new `GrowthMonth` (`month` as
  `YYYY-MM`, `count`). An unknown company gives `found=False` and no months; a known one gets
  its 12 months, zeros included. Cost: 1 record when at least one month is above zero. No live
  call was made; the models follow the spec of the four endpoints.

- **2026-12-22** — Synced the 2026-12-15 and 2026-12-21 changelog entries. Docstrings, README
  and this file only: no type, model or enum changed, and `gen_enums.py --fetch` gave no
  difference. **(1) Country code lists take up to 150 codes** (changelog 2026-12-21; before,
  50, and 10 in a waterfall tier): `people.location.country_code`, `company.hq.country_code`,
  `job.location.country_code`, and `country_code` on `search.employee_finder`, in `include`
  and in `exclude`. The legacy plain list in a waterfall tier's `location` takes 150 too (live
  calls: 150 codes pass, 151 give a `422` on `cascade[0].location.country_code.include`), and
  the other lists of a tier keep their cap of 10. The `country_codes` of the two
  `signal.*_by_job_title` methods keep 1 to 50. The caps stay documented, not enforced.
  **(2) Double quotes match a phrase** (changelog 2026-12-15): words in double quotes inside a
  filter value match side by side and in that order, and words outside the quotes must still
  all match, in any order. It works in the job title, job description, education, city, state,
  company name, keywords and lead investor filters; `[brackets]` keep their exact match where
  they had it. The value stays a plain string, so no type changed. **Not added:** the eight
  `POST /v2/enrichment/<name>/bulk` endpoints of the live spec are left out of the SDK on
  purpose, at the API owner's request. Do not add them in a sync until the owner asks for them.
