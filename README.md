# blitz-api-py

[![PyPI version](https://img.shields.io/pypi/v/blitz-api-py.svg)](https://pypi.org/project/blitz-api-py/)
[![types: py.typed](https://img.shields.io/badge/types-py.typed-blue.svg)](https://pypi.org/project/blitz-api-py/)
[![CI](https://github.com/api-blitz/blitz-api-py/actions/workflows/ci.yml/badge.svg)](https://github.com/api-blitz/blitz-api-py/actions/workflows/ci.yml)
[![license: MIT](https://img.shields.io/pypi/l/blitz-api-py.svg)](./LICENSE)

The typed Python SDK for the [Blitz API](https://blitz-api.ai) — B2B data, search,
and enrichment.

- **Fully typed** — Pydantic v2 response models with attribute access and IDE
  autocomplete, `TypedDict` request filters, and a shipped `py.typed` marker so
  mypy/pyright see the types in your own code.
- **Sync & async** — `BlitzAPI` and `AsyncBlitzAPI` over `httpx`.
- **Resilient** — built-in client-side rate limiting, retries with backoff on
  `429`/`5xx`, and a typed exception hierarchy.
- **Forward-compatible** — new fields the API adds never break deserialization.
- **1:1 with the API** — request filters and response fields are snake_case,
  matching [docs.blitz-api.ai](https://docs.blitz-api.ai).

> Create and manage API keys at [app.blitz-api.ai](https://app.blitz-api.ai).

> **Billing.** Blitz bills **per result**. A bare `for person in client.search.people(...)`
> loop streams every match up to the server-side limit (people: 50k results), which can be
> a lot of records. Bound spend with **`max_items`** (a client-side total cap on
> `.collect()` / `.auto_paging_iter()`, never sent on the wire) — details in
> [Pagination](#pagination).

## Contents

- [Installation](#installation)
- [Quickstart](#quickstart)
- [Example: find, enrich, collect](#example-find-enrich-collect)
- [Authentication](#authentication)
- [Endpoints](#endpoints)
- [Pagination](#pagination)
- [Usage & rate limit (`fair_usage`)](#usage--rate-limit-fair_usage)
- [Configuration](#configuration)
- [Error handling](#error-handling)
- [Forward compatibility](#forward-compatibility)
- [Development](#development)

## Installation

```bash
pip install blitz-api-py
# or: poetry add blitz-api-py   /   uv add blitz-api-py
```

Requires Python 3.10+.

## Quickstart

```python
from blitz_api import BlitzAPI
from blitz_api.types import Industry, JobLevel

# api_key defaults to the BLITZ_API_KEY environment variable.
with BlitzAPI() as client:
    # Health-check the key before a batch job.
    info = client.account.key_info()
    print(info.valid, info.records_remaining, info.max_requests_per_seconds)
    # Result limits per search endpoint: page size and total across all pages.
    for limit in info.limits:
        print(limit.path, limit.max_results_per_page, limit.max_results_total)

    # LinkedIn profile URL -> verified work email.
    email = client.enrichment.email(
        person_linkedin_url="https://www.linkedin.com/in/example-person",
    )
    if email.found:
        print(email.email)

    # Search people with typed, autocompleted filters.
    people = client.search.people(
        company={"industry": {"include": [Industry.SOFTWARE_DEVELOPMENT]}},
        people={"job_level": [JobLevel.VP]},
        max_results=10,
    )
    for person in people.results:
        print(person.full_name, person.headline)
```

### Async

```python
import asyncio
from blitz_api import AsyncBlitzAPI

async def main() -> None:
    async with AsyncBlitzAPI() as client:
        result = await client.enrichment.company(
            company_linkedin_url="https://www.linkedin.com/company/placeholder-co",
        )
        print(result.company.name if result.company else None)

asyncio.run(main())
```

## Example: find, enrich, collect

A complete flow — find people, enrich each one's verified work email, collect the
contacts. `max_items` caps the total fetched so the run can't surprise you with records.

```python
from blitz_api import BlitzAPI
from blitz_api.types import Industry, JobLevel

client = BlitzAPI()  # reads BLITZ_API_KEY

# 1. Find up to 25 VPs at software companies (typed filters, 1:1 with the API).
leads = client.search.people(
    company={"industry": {"include": [Industry.SOFTWARE_DEVELOPMENT]}},
    people={"job_level": [JobLevel.VP]},
    max_results=25,
).collect(max_items=25)  # client-side total cap — bounds record spend

# 2. Enrich each lead's verified work email from their LinkedIn profile URL.
contacts: list[dict[str, str | None]] = []
for person in leads:
    if not person.linkedin_url:
        continue
    result = client.enrichment.email(person_linkedin_url=person.linkedin_url)
    if result.found:
        contacts.append({"name": person.full_name, "email": result.email})

print(f"Collected {len(contacts)} contacts")
```

What comes back is typed and snake_case. A `Person` from the search above (fields are a
**superset** — only what the profile has is populated, and unknown fields the API adds
later are preserved):

```python
Person(
    full_name="Jordan Lee",
    # Derived from the matched position as "<job title> | @<employer>" — not the
    # free-text headline written on the LinkedIn profile.
    headline="VP of Engineering | @Acme",
    linkedin_url="https://www.linkedin.com/in/example-person",
    location=Location(city="San Francisco", state_code="CA", country_code="US", continent="North America"),
    # Only the position that matched your filters — `job_is_current` says whether it
    # is current (past jobs are searched only with `include_past_jobs`).
    # `job_duration_months` counts the months in the position.
    experiences=[
        Experience(
            job_title="VP of Engineering",
            company_name="Acme",
            job_is_current=True,
            job_duration_months=19,
        )
    ],
    # first_name, last_name, skills, education, certifications, … also present
)
```

**How many positions land in `experiences[]` depends on the endpoint.** `search.people`,
`search.employee_finder` and `search.waterfall_icp` return one row per person, with only
the position that matched. If you need the person's whole career in profile order,
`enrichment.person` returns it (1 record on success, free on a miss):

```python
if person.linkedin_url:  # optional on Person; the call requires a str
    result = client.enrichment.person(person_linkedin_url=person.linkedin_url)
    if result.found and result.person:
        for exp in result.person.experiences:  # every position held, in profile order
            print(exp.job_title, exp.company_name, exp.job_is_current)
```

And `enrichment.email(...)` returns:

```python
EmailEnrichmentResponse(
    found=True,
    email="jordan@acme.com",
    all_emails=[EmailMatch(email="jordan@acme.com", email_domain="acme.com")],
)
```

## Authentication

Pass the key explicitly or via the `BLITZ_API_KEY` environment variable:

```python
client = BlitzAPI(api_key="sk_...")          # explicit
client = BlitzAPI()                           # reads BLITZ_API_KEY
```

The key is sent in the `x-api-key` header. Never expose it in client-side code —
always call the API from your backend.

## Endpoints

All methods are grouped into eleven namespaces:

| Namespace | Methods |
| --- | --- |
| `client.account` | `key_info()` |
| `client.search` | `people()`, `companies()`, `employee_finder()`, `waterfall_icp()` |
| `client.jobs` | `search()`, `company()` |
| `client.company` | `tam_by_jobs()`, `tam_by_people()` |
| `client.enrichment` | `person()`, `email()`, `phone()`, `email_to_person()`, `phone_to_person()`, `company()`, `domain_to_linkedin()`, `linkedin_to_domain()`, `company_distribution_by_country()`, `company_distribution_by_department()` |
| `client.utils` | `current_date()` |
| `client.changelog` | `list()` |
| `client.feedback` | `send()` |
| `client.identity` | `person_match()`, `company_match()` |
| `client.privacy` | `opt_outs()` |
| `client.signal` | `employee_growth()`, `employee_growth_by_job_title()`, `job_posting_growth()`, `job_posting_growth_by_job_title()` |

Every method returns a typed Pydantic model (see `blitz_api.types`). Enum-backed
filter fields (e.g. `Industry`, `JobLevel`, `Continent`) accept either an enum
member or a raw string.

### Hiring signals and mail provider

```python
from blitz_api import BlitzAPI
from blitz_api.types import JobLevel, MxProvider

client = BlitzAPI()

# VPs who started a job in the last 90 days, at companies on Google Workspace, who
# graduated in 2015 or later. `is_recent_hire` is a key of `people`.
page = client.search.people(
    company={"mx": {"provider": {"include": [MxProvider.GOOGLE]}}},
    people={
        "job_level": [JobLevel.VP],
        "education": {"end_year": {"min": 2015}},
        "is_recent_hire": True,
    },
)

# Also search jobs a person held before: your job and company filters must hold in the
# same job, which comes back in `experiences` with `job_is_current` set. Past jobs only:
client.search.people(people={"include_active_jobs": False, "include_past_jobs": True})

# The waterfall takes the same three flags per cascade tier: try recent hires first, then
# fall back to anyone in the role.
client.search.waterfall_icp(
    company_linkedin_url="https://www.linkedin.com/company/openai",
    cascade=[
        {"include_title": ["CTO"], "is_recent_hire": True},
        {"include_title": ["CTO"]},
    ],
)
```

Where the flags go depends on the route, and the API rejects a flag in the wrong place with a
`422`:

| Route | `is_recent_hire` | `include_active_jobs` / `include_past_jobs` |
| --- | --- | --- |
| `search.people` | key of `people` | key of `people` |
| `company.tam_by_people` | key of `people` | — |
| `search.waterfall_icp` | key of each `cascade` tier | key of each `cascade` tier |
| `search.employee_finder` | top-level argument | — |
| `enrichment.company_distribution_by_country` / `_by_department` | top-level argument | — |

### Countries, continents and sales regions

`country_code`, `continent` and `sales_region` take `include` and `exclude` lists in
`people["location"]`, in `company["hq"]` and in the `location` of a waterfall tier. `exclude`
never drops a record with no value on file, and a plain list is still accepted and read as
`include`. A country code has two letters, in any letter case, and `UK` is read as `GB`. A
value of any other length is a `422`, except `WORLD` in the codes to keep, which means every
country. A country code list takes up to 150 codes; the other filter lists take up to 50
entries, and 10 in the `location` of a waterfall tier.

```python
# People in Europe, outside France and Germany, whose job description mentions outbound.
page = client.search.people(
    company={"hq": {"sales_region": {"exclude": ["APAC"]}}},
    people={
        "job_description": {"include": ["outbound prospecting"], "exclude": ["internship"]},
        "location": {
            "continent": {"include": ["Europe"]},
            "country_code": {"exclude": ["FR", "DE"]},
        },
    },
)
```

`people["job_description"]` on `search.people` and `company.tam_by_people` matches phrases
against the description of the job (`include` up to 50 phrases, `exclude` up to 20), and
`company["mx"]` also filters `jobs.search` and `company.tam_by_jobs`. Each company carries
`revenue_range`, the label of its yearly revenue band (`None` when the band is unknown).

`search.employee_finder` also takes `job_title` and `job_description`, each a dict with
`include` and `exclude` lists of phrases. They are matched against the person's current job
at the company, the same job as `job_level`, `job_function` and `is_recent_hire`. Wrap a
`job_title` phrase in `[brackets]` to match the whole title exactly; `job_description` has
no exact match. Each list takes up to 50 phrases (`job_description["exclude"]`: 20).

Put words in double quotes inside a phrase, such as `'"Head of Sales"'`, to match them side
by side and in that order. Words outside the quotes must still all match, in any order. This
works in the job title, job description, education, city, state, company name, keywords and
lead investor filters of the search, TAM and jobs methods.

```python
# Sales leaders at one company whose job description mentions Salesforce, interns left out.
employees = client.search.employee_finder(
    company_linkedin_url="https://www.linkedin.com/company/openai",
    job_title={"include": ["[Head of Sales]", "Account Executive"], "exclude": ["Intern"]},
    job_description={"include": ["Salesforce"]},
)
for person in employees.auto_paging_iter(max_items=100):
    job = person.experiences[0] if person.experiences else None
    if job:
        print(person.full_name, job.job_title, job.job_duration_months)
```

Every `experiences[]` entry carries `job_duration_months`: the number of months in the
position, up to the current month for a current position and up to `job_end_date` for a past
one (the start and end months both count). It is `None` when `job_start_date` is missing, or
when a past position has no `job_end_date`.

Setting both `include_*_jobs` flags to `False` is a `422`. `MxProvider.ANY` stands for
*every* provider: in `include` it keeps companies with mail data, in `exclude` it keeps
companies with none.

## Pagination

The search, jobs and TAM methods return an **auto-paginating page**: iterate it and the
SDK fetches each subsequent page for you. `search.people`/`search.companies`,
`jobs.search`/`jobs.company` and `company.tam_by_jobs`/`company.tam_by_people` are
cursor-based; `search.employee_finder` is page-based — all behave identically here.

> **`max_results` is the page size, not a total.** It's results per page (up to 50, or your
> plan's `max_results_per_page` from `key_info().limits`), and the API
> **bills 1 record per result returned**. A bare `for person in client.search.people(...)`
> loop streams *every* match up to the server-side limit (by default people / companies /
> TAM: 50k results; employee finder: 10k; jobs: 5k; your plan's values are
> `max_results_total` in `key_info().limits`), which can be a lot of records. Bound it with **`max_items`** on
> `.collect()` / `.auto_paging_iter()` (a client-side total cap — never sent on the wire),
> `break` out of the loop, or drive pages manually.

```python
# Iterate every matching person across all pages — no cursor handling needed.
for person in client.search.people(people={"job_level": ["VP"]}):
    print(person.full_name)

# Async works the same way.
async for person in await async_client.search.people(people={"job_level": ["VP"]}):
    ...

# Bound how much you pull.
for person in client.search.people(...).auto_paging_iter(max_items=200):
    ...

# Per-page control: inspect totals / cursors as you go.
for page in client.search.companies(company={...}).iter_pages(max_pages=5):
    print(page.total_results, len(page.results), page.cursor)

# Jobs are cursor-paginated too — surface hiring signals matching your ICP.
for job in client.jobs.search(
    job={"title": {"include": ["Head of Sales"]}, "date_posted": {"last_days": 30}},
    company={"industry": {"include": ["Software Development"]}, "size": {"include": ["51-200"]}},
).auto_paging_iter(max_items=200):
    print(job.company_name, job.title, job.location.city if job.location else None)

# The TAM builders page the same way — distinct companies, each with its match count.
for match in client.company.tam_by_people(
    company={"industry": {"include": ["Software Development"]}},
    people={"job_level": ["VP"], "min_per_company": 3},
).auto_paging_iter(max_items=200):
    print(match.company.name if match.company else None, match.matched_people)

# Or page manually.
page = client.search.people(people={...}, max_results=50)
print(page.results, page.cursor)
nxt = page.get_next_page()        # None once exhausted
```

The page types (`CursorPage`, `PageNumberPage`, and their `Async*` variants) are
exported from `blitz_api`.

### Feedback

`client.feedback.send` sends a bug report, a feature request, or any other feedback to the
Blitz team (0 records; every API key can call it, whatever endpoints the key has access
to). `subject` (up to 200 characters), `message` (up to 4,000) and `contact` (the email
address where the Blitz team can reach you) are all required. It returns a confirmation,
with no ticket id and no reply:

```python
sent = client.feedback.send(
    subject="Company search returns no results for French software companies",
    message="POST /v2/search/companies returns 0 results (request id ...). I expected about 200 companies.",
    contact="jane@example.com",
)
print(sent.success, sent.message)
```

The two `client.identity` methods find the person behind a name, or the company behind a
name, a domain or a LinkedIn URL. Each returns a `status` of `matched` (the answer is in
`match`, with a `confidence` from 0 to 1), `ambiguous` (choose among up to 10
`candidates`) or `not_found`. 1 record for `matched` or `ambiguous`, 0 records for
`not_found`. `person_match` needs `last_name`; `company_match` needs at least one of
`company_name`, `company_domain` and `company_linkedin_url`:

```python
person = client.identity.person_match(
    last_name="Durand",
    first_name="Marie",
    company_domain="acme.com",
    job_title="Head of Finance",
)
if person.status == "matched" and person.match is not None:
    print(person.match.linkedin_url, person.match.confidence)

company = client.identity.company_match(company_name="Acme", location="Lyon, France")
for c in company.candidates:
    print(c.name, c.domain, c.confidence)
```

### Privacy opt-outs

`client.privacy.opt_outs` lists the people your account received who asked to have their
data deleted or not sold or shared, and who were removed in the last 90 days, newest first
(0 records; every API key can call it). Each opt-out has a stable `id`, `requested_at`
(`YYYY-MM-DD`), `action` (`delete_and_suppress`: delete the data you received and add these
identifiers to your suppression list), and only the values your account received, as
plain values: `linkedin_urls` as they are, `emails` trimmed and in lower case, `phones` in
E.164 (`+`, country code, number). Put an email trimmed and in lower case, and a phone in
E.164, to match your own contacts. It is cursor-paginated, and `max_results` is 1 to 100
per page (default 50):

```python
opted_out: set[str] = set()
for o in client.privacy.opt_outs():
    opted_out.update(o.emails, o.phones)
remove = " Jane.Doe@Example.com ".strip().lower() in opted_out
```

### Employee and job posting growth

The four `client.signal` methods count, month by month for 12 months, the employees of a
company (`employee_growth`, `employee_growth_by_job_title`) or the jobs it posted
(`job_posting_growth`, `job_posting_growth_by_job_title`). Each takes a
`company_linkedin_url` and returns `months`, one `GrowthMonth` (`month`, `count`) per month
(`month` is `YYYY-MM`). The employee counts are taken on the last day of each of the 12
months that end two months ago; the job posting counts cover the last 12 months, the current
month up to today. `employee_growth` filters by `job_function` (default `All`) and
`country_code` (where the people live, default `World`), `job_posting_growth` by
`country_code` (the job location). The two `_by_job_title` methods take `job_titles` (1 to
50 phrases: `[Head of Sales]` matches the whole title exactly, `"Head of Sales"` the words
side by side) and `country_codes` (default `["World"]`). 1 record when at least one month is
above zero; an unknown company gives `found=False` with no months, for 0 records:

```python
headcount = client.signal.employee_growth(
    company_linkedin_url="https://www.linkedin.com/company/openai",
    job_function="Engineering",
    country_code="US",
)
for m in headcount.months:
    print(m.month, m.count)

postings = client.signal.job_posting_growth_by_job_title(
    company_linkedin_url="https://www.linkedin.com/company/openai",
    job_titles=["Software Engineer", "[Head of Sales]"],
    country_codes=["US", "FR"],
)
if postings.found:
    print([m.count for m in postings.months])
```

## Usage & rate limit (`fair_usage`)

Every `/v2` response carries a `fair_usage` block: what the call cost, what's left on
the plan, your rate-limit headroom, and a request id to quote to support. It's on every
response model and on every page, so you can meter a long run without extra `key_info()`
calls. `feedback.send()` and the `privacy.opt_outs()` pages are the `/v2` responses without
`fair_usage` (it is `None` there).

```python
result = client.enrichment.email(person_linkedin_url="https://www.linkedin.com/in/example")
if result.fair_usage is not None:
    print(result.fair_usage.records_used)        # what this call cost
    print(result.fair_usage.records_remaining)   # a number, or "unlimited"
    print(result.fair_usage.next_reset_at)       # None on an unlimited plan
    print(result.fair_usage.request_id)          # quote this to support
    if result.fair_usage.rate_limit is not None: # absent on account.key_info()
        print(result.fair_usage.rate_limit.remaining_this_second)

# Pages carry the block of the request that fetched them.
for page in client.search.people(people={"job_level": ["VP"]}).iter_pages(max_pages=5):
    print(page.fair_usage.records_used if page.fair_usage else None)
```

Every `APIStatusError` carries the block of the error body in `err.fair_usage` (`None`
when the body has none). On an error only `request_id` and `records_used` are always set.
On an `InsufficientRecordsError` (`402`) it also says when the balance resets:

```python
except InsufficientRecordsError as err:
    if err.fair_usage is not None:
        print("resets at", err.fair_usage.next_reset_at)
```

## Configuration

```python
client = BlitzAPI(
    api_key=None,                 # falls back to BLITZ_API_KEY
    base_url="https://api.blitz-api.ai",
    timeout=30.0,                 # seconds, or an httpx.Timeout
    max_retries=3,                # retries on 429 / 5xx / network errors
    rate_limit_rps=5.0,           # client-side throttle; None to disable
)
```

The client-side rate limiter is a sliding window — at most `rate_limit_rps` requests
in any rolling second — applied **per endpoint**: each endpoint (e.g. `.email` vs
`.phone`) is throttled independently, mirroring the API's own limit, which is also per
endpoint and set by your plan (5 req/s on the free trial, 10 on Start, 25 on Scale,
custom on Build Your Infra; 50 on plans created before 2026-09-30). The API counts it per
account, so every API key of the account shares it; check yours via
`client.account.key_info().max_requests_per_seconds`. The default `5.0` is the free-trial
limit — raise it to your key's limit to use the full budget. A single
client instance therefore stays under the limit on every endpoint, so a burst on one
never blocks another. Across multiple processes (or several keys of one account) — which
share an endpoint's budget — you may still hit `429`; the retry path handles that.

Every method also accepts a per-call `timeout` (seconds or an `httpx.Timeout`) when one
endpoint needs longer than the client default:

```python
client.search.people(people={"job_level": ["VP"]}, timeout=10.0)
```

## Error handling

```python
from blitz_api import (
    BlitzError, AuthenticationError, InsufficientRecordsError,
    NotFoundError, RateLimitError, APIStatusError, APIConnectionError,
    APITimeoutError, APIResponseValidationError,
)

try:
    client.enrichment.email(person_linkedin_url="...")
except InsufficientRecordsError as err:
    ...                            # 402 — out of records; err.fair_usage.next_reset_at
except AuthenticationError:
    ...                            # 401 — missing/invalid key, or no access to this endpoint
except APIStatusError as err:
    print(err.status_code, err.message, err.body)
except APIResponseValidationError:
    ...                            # 2xx whose body wasn't valid / didn't match the model
except BlitzError:
    ...                            # base class for everything this SDK raises
```

`429` and `5xx` are retried automatically (with backoff) up to `max_retries`;
`401`/`402`/`404`/`422`/`423` raise immediately. Connect timeouts and connection errors are retried,
but a **read timeout is not** — the server may already have processed (and billed) the
request, so it surfaces as `APITimeoutError` rather than risking a double charge.

An invalid request body (including an unknown field at any depth) raises `APIStatusError`
with `status_code == 422`: `err.message` sums up the first three problems, and
`err.body["errors"]` lists up to 20 of them, each as `{"field": ..., "message": ...}` with the
full field path and what to fix. A locked account gets `423`
(`{"blocked": true, "message": ...}`), also raised as `APIStatusError`.

## Forward compatibility

Response models subclass a base configured with `extra="allow"`, so a field the API adds
before this SDK models it is still present on the parsed object (via attribute access or
`.model_extra`). Known fields stay precisely typed.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md) for local setup, the test/type/lint
commands, the enum code generator, and the automated release process.

## License

[MIT](LICENSE)
