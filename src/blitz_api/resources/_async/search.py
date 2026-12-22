"""The Search resource: ``client.search``."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..._compat import TimeoutParam
from ..._pagination_async import AsyncCursorPage, AsyncPageNumberPage
from ...types.filters import (
    CascadeTier,
    CompanyFilter,
    ContinentValue,
    JobFunctionValue,
    JobLevelValue,
    KeywordFilter,
    PeopleCompanyFilter,
    PeopleFilter,
    SalesRegionValue,
    SearchPeopleFilter,
)
from ...types.search import WaterfallIcpResponse
from ...types.shared import Company, Person

if TYPE_CHECKING:
    from ..._client import AsyncBlitzAPI

_PEOPLE = "/v2/search/people"
_COMPANIES = "/v2/search/companies"
_EMPLOYEE_FINDER = "/v2/search/employee-finder"
_WATERFALL = "/v2/search/waterfall-icp-keyword"


class AsyncSearchResource:
    def __init__(self, client: AsyncBlitzAPI) -> None:
        self._client = client

    async def people(
        self,
        *,
        company: PeopleCompanyFilter | None = None,
        people: SearchPeopleFilter | PeopleFilter | None = None,
        max_results: int | None = None,
        cursor: str | None = None,
        timeout: TimeoutParam = None,
    ) -> AsyncCursorPage[Person]:
        """Search people across many companies, combining company and persona filters.

        Which of a person's jobs are searched is set in ``people``: ``is_recent_hire``
        (job started in the last 90 days), ``include_active_jobs`` and ``include_past_jobs``
        (see :class:`~blitz_api.types.SearchPeopleFilter`). Your job and company filters must hold
        in the **same** job, which is returned in ``experiences`` with ``job_is_current`` set.

        Auto-paginates over every matching person when the result is iterated; use
        ``.iter_pages()`` or the ``cursor=`` arg for manual control.
        """
        body = {"company": company, "people": people, "max_results": max_results, "cursor": cursor}
        return await self._client._request(
            "POST", _PEOPLE, body=body, cast_to=AsyncCursorPage[Person], timeout=timeout
        )

    async def companies(
        self,
        *,
        company: CompanyFilter | None = None,
        max_results: int | None = None,
        cursor: str | None = None,
        timeout: TimeoutParam = None,
    ) -> AsyncCursorPage[Company]:
        """Find companies matching ICP filters (industry, size, HQ, revenue, ...).

        Auto-paginates over every matching company; use ``.iter_pages()`` or ``cursor=``
        for manual control.
        """
        body = {"company": company, "max_results": max_results, "cursor": cursor}
        return await self._client._request(
            "POST", _COMPANIES, body=body, cast_to=AsyncCursorPage[Company], timeout=timeout
        )

    async def employee_finder(
        self,
        *,
        company_linkedin_url: str,
        country_code: list[str] | None = None,
        continent: list[ContinentValue] | None = None,
        sales_region: list[SalesRegionValue] | None = None,
        job_level: list[JobLevelValue] | None = None,
        job_function: list[JobFunctionValue] | None = None,
        job_title: KeywordFilter | None = None,
        job_description: KeywordFilter | None = None,
        min_connections_count: int | None = None,
        is_recent_hire: bool | None = None,
        max_results: int | None = None,
        page: int | None = None,
        timeout: TimeoutParam = None,
    ) -> AsyncPageNumberPage[Person]:
        """Search employees at a single company, with page-based pagination.

        ``job_level``, ``job_function``, ``job_title``, ``job_description`` and
        ``is_recent_hire`` must all hold in the same job: the person's **current** job at
        the company.

        ``job_title`` and ``job_description`` each take ``include`` / ``exclude`` lists of
        phrases. A title matches when it has every word of at least one ``include`` phrase;
        wrap a phrase in brackets (``"[Head of Sales]"``) to match the whole title exactly,
        ignoring case and accents. Put words in double quotes inside a phrase
        (``'"Head of Sales"'``) to match them side by side and in that order; this works in
        both filters. A description matches when every word of a phrase appears
        in it, in any order (only its first 10,000 characters are searched); brackets give
        no exact match there. ``exclude`` drops a job that matches any phrase, and
        ``job_description["exclude"]`` never drops a job with no description.

        ``is_recent_hire=True`` keeps only people whose job started in the last 90 days (a
        job with no start date never matches).

        Each list is capped at 50 entries, except ``country_code`` (150) and
        ``job_description["exclude"]`` (20); a longer one is a ``422``. ``country_code`` takes
        two-letter ISO 3166-1 codes in any letter case (``UK`` is read as ``GB``; a value of
        any other length is a ``422``). It defaults to ``["WORLD"]`` server-side: a list
        holding ``"WORLD"`` drops the country filter. ``min_connections_count`` runs 0-500
        (``0`` = no lower bound).

        Auto-paginates over every matching employee; use ``.iter_pages()`` or ``page=``
        for manual control.
        """
        body = {
            "company_linkedin_url": company_linkedin_url,
            "country_code": country_code,
            "continent": continent,
            "sales_region": sales_region,
            "job_level": job_level,
            "job_function": job_function,
            "job_title": job_title,
            "job_description": job_description,
            "min_connections_count": min_connections_count,
            "is_recent_hire": is_recent_hire,
            "max_results": max_results,
            "page": page,
        }
        return await self._client._request(
            "POST",
            _EMPLOYEE_FINDER,
            body=body,
            cast_to=AsyncPageNumberPage[Person],
            timeout=timeout,
        )

    async def waterfall_icp(
        self,
        *,
        company_linkedin_url: str,
        cascade: list[CascadeTier],
        profile_min_connections: int | None = None,
        max_results: int | None = None,
        timeout: TimeoutParam = None,
    ) -> WaterfallIcpResponse:
        """Find the best decision-maker at a company via a prioritized cascade.

        ``profile_min_connections`` sets the minimum LinkedIn connections for a match
        (server defaults to ``0`` — i.e. **no** floor — when omitted).

        Recent-hire and past-job scoping is per tier, set on each :class:`CascadeTier`:
        ``is_recent_hire`` (job started in the last 90 days), ``include_active_jobs`` and
        ``include_past_jobs``. With ``include_past_jobs`` a tier finds people by a job they
        held *before* at the company; the company and that tier's title filters must then hold
        in the **same** job, which is returned in ``experiences`` with ``job_is_current`` set.

        Each tier's ``location`` takes the same object as ``people.location`` on
        ``search.people`` (:class:`~blitz_api.types.PeopleLocationFilter`): a person must match
        every field you set, and leaving it out searches the whole world. Here each list takes
        at most 10 values, except the ``country_code`` lists, which take up to 150 codes (a
        longer one is a ``422``).
        """
        body = {
            "company_linkedin_url": company_linkedin_url,
            "cascade": cascade,
            "profile_min_connections": profile_min_connections,
            "max_results": max_results,
        }
        return await self._client._request(
            "POST", _WATERFALL, body=body, cast_to=WaterfallIcpResponse, timeout=timeout
        )
