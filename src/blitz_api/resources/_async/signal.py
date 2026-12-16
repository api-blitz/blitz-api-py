"""The Signal resource: ``client.signal``."""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

from ..._compat import TimeoutParam
from ...types.filters import JobFunctionValue
from ...types.signal import (
    EmployeeGrowthByJobTitleResponse,
    EmployeeGrowthResponse,
    JobPostingGrowthByJobTitleResponse,
    JobPostingGrowthResponse,
)

if TYPE_CHECKING:
    from ..._client import AsyncBlitzAPI

_EMPLOYEE_GROWTH = "/v2/signal/company-employee-growth"
_EMPLOYEE_GROWTH_BY_JOB_TITLE = "/v2/signal/company-employee-growth-by-job-title"
_JOB_POSTING_GROWTH = "/v2/signal/company-job-posting-growth"
_JOB_POSTING_GROWTH_BY_JOB_TITLE = "/v2/signal/company-job-posting-growth-by-job-title"


class AsyncSignalResource:
    def __init__(self, client: AsyncBlitzAPI) -> None:
        self._client = client

    async def employee_growth(
        self,
        *,
        company_linkedin_url: str,
        job_function: JobFunctionValue | Literal["All"] | None = None,
        country_code: str | None = None,
        timeout: TimeoutParam = None,
    ) -> EmployeeGrowthResponse:
        """Get the number of employees of a company at the end of each month.

        It covers the 12 months that end two months ago (in December: November to October).
        Filter by job function, by country, or both. Costs **1 record** when at least one month
        is above zero.

        Args:
            company_linkedin_url: LinkedIn page URL of the company.
            job_function: Job function to count, or ``All`` (the server default) for every
                job function. Each person counts under one job function only. ``Other`` also
                counts the positions with no classified job function.
            country_code: Two-letter ISO 3166-1 country code of where the people live today,
                such as ``FR`` or ``GB``, or ``World`` (the server default) for every country.
                Letter case does not matter, and ``UK`` is read as ``GB``.
        """
        return await self._client._request(
            "POST",
            _EMPLOYEE_GROWTH,
            body={
                "company_linkedin_url": company_linkedin_url,
                "job_function": job_function,
                "country_code": country_code,
            },
            cast_to=EmployeeGrowthResponse,
            timeout=timeout,
        )

    async def employee_growth_by_job_title(
        self,
        *,
        company_linkedin_url: str,
        job_titles: list[str],
        country_codes: list[str] | None = None,
        timeout: TimeoutParam = None,
    ) -> EmployeeGrowthByJobTitleResponse:
        """Get the number of employees of a company with one of the job titles, each month.

        It counts the employees who hold one of the job titles and live in one of the
        countries, at the end of each of the 12 months that end two months ago (in December:
        November to October). Costs **1 record** when at least one month is above zero.

        Args:
            company_linkedin_url: LinkedIn page URL of the company.
            job_titles: Job titles to count, 1 to 50. A person matches when the title of their
                position at the company has all the words of at least one phrase. Put a phrase
                in square brackets, such as ``[Head of Sales]``, to match the whole title
                exactly, ignoring case and accents. Put a phrase in double quotes, such as
                ``"Head of Sales"``, to match its words side by side and in that order,
                anywhere in the title. Words outside the quotes must also match, in any order.
            country_codes: Two-letter ISO 3166-1 country codes where the people live, 1 to 50,
                such as ``FR`` or ``GB``. A person matches when they live in one of them.
                Letter case does not matter, and ``UK`` is read as ``GB``. Leave it out (the
                server default is ``["World"]``) or put ``World`` in the list to count every
                country.
        """
        return await self._client._request(
            "POST",
            _EMPLOYEE_GROWTH_BY_JOB_TITLE,
            body={
                "company_linkedin_url": company_linkedin_url,
                "job_titles": job_titles,
                "country_codes": country_codes,
            },
            cast_to=EmployeeGrowthByJobTitleResponse,
            timeout=timeout,
        )

    async def job_posting_growth(
        self,
        *,
        company_linkedin_url: str,
        country_code: str | None = None,
        timeout: TimeoutParam = None,
    ) -> JobPostingGrowthResponse:
        """Get the number of jobs a company posted each month.

        It covers the last 12 months (the current month is counted up to today). Filter by job
        location country. Costs **1 record** when at least one month is above zero.

        Args:
            company_linkedin_url: LinkedIn page URL of the company.
            country_code: Two-letter ISO 3166-1 country code of the job location to count, such
                as ``FR`` or ``GB``, or ``World`` (the server default) for every country.
                Letter case does not matter, and ``UK`` is read as ``GB``.
        """
        return await self._client._request(
            "POST",
            _JOB_POSTING_GROWTH,
            body={
                "company_linkedin_url": company_linkedin_url,
                "country_code": country_code,
            },
            cast_to=JobPostingGrowthResponse,
            timeout=timeout,
        )

    async def job_posting_growth_by_job_title(
        self,
        *,
        company_linkedin_url: str,
        job_titles: list[str],
        country_codes: list[str] | None = None,
        timeout: TimeoutParam = None,
    ) -> JobPostingGrowthByJobTitleResponse:
        """Get the number of jobs a company posted with one of the job titles, each month.

        It counts the postings with one of the job titles and a job location in one of the
        countries, for the last 12 months (the current month is counted up to today). Costs
        **1 record** when at least one month is above zero.

        Args:
            company_linkedin_url: LinkedIn page URL of the company.
            job_titles: Job titles to count, 1 to 50. A posting matches when its title has all
                the words of at least one phrase. Put a phrase in square brackets, such as
                ``[Head of Sales]``, to match the whole title exactly, ignoring case and
                accents. Put a phrase in double quotes, such as ``"Head of Sales"``, to match
                its words side by side and in that order, anywhere in the title. Words outside
                the quotes must also match, in any order.
            country_codes: Two-letter ISO 3166-1 country codes of the job location to count, 1
                to 50, such as ``FR`` or ``GB``. A posting matches when it is in at least one
                of them. Letter case does not matter, and ``UK`` is read as ``GB``. Leave it
                out (the server default is ``["World"]``) or put ``World`` in the list to
                count every country.
        """
        return await self._client._request(
            "POST",
            _JOB_POSTING_GROWTH_BY_JOB_TITLE,
            body={
                "company_linkedin_url": company_linkedin_url,
                "job_titles": job_titles,
                "country_codes": country_codes,
            },
            cast_to=JobPostingGrowthByJobTitleResponse,
            timeout=timeout,
        )
