"""Response models for the Signal resource."""

from __future__ import annotations

from ._models import BlitzList, BlitzModel, BlitzResponse

__all__ = [
    "GrowthMonth",
    "EmployeeGrowthResponse",
    "EmployeeGrowthByJobTitleResponse",
    "JobPostingGrowthResponse",
    "JobPostingGrowthByJobTitleResponse",
]


class GrowthMonth(BlitzModel):
    """One month of a growth series: the month and its count."""

    #: Calendar month, ``YYYY-MM``.
    month: str | None = None
    #: The count of the month. Each response model says what it counts.
    count: int | None = None


class EmployeeGrowthResponse(BlitzResponse):
    """Result of ``signal.employee_growth``.

    ``found`` is ``False`` when the company is unknown: ``months`` is then empty and no record
    is charged. A known company gets its 12 months, zeros included.
    """

    found: bool | None = None
    company_linkedin_url: str | None = None
    #: The requested job function, or ``All`` when the count is not filtered by job function.
    job_function: str | None = None
    #: The requested ISO 3166-1 alpha-2 country code, in upper case (``UK`` is read as ``GB``),
    #: or ``World`` when the count is not filtered by country.
    country_code: str | None = None
    #: One entry per month. ``count`` is the people at the company on the last day of the month
    #: who count under the job function and live in the country.
    months: BlitzList[GrowthMonth] = []


class EmployeeGrowthByJobTitleResponse(BlitzResponse):
    """Result of ``signal.employee_growth_by_job_title``.

    ``found`` is ``False`` when the company is unknown: ``months`` is then empty and no record
    is charged. A known company gets its 12 months, zeros included.
    """

    found: bool | None = None
    company_linkedin_url: str | None = None
    #: The requested job titles.
    job_titles: BlitzList[str] = []
    #: The requested ISO 3166-1 alpha-2 country codes, in upper case and without duplicates
    #: (``UK`` is read as ``GB``), or the one value ``World`` when the count is not filtered
    #: by country.
    country_codes: BlitzList[str] = []
    #: One entry per month. ``count`` is the people with one of the job titles at the company
    #: on the last day of the month who live in one of the countries.
    months: BlitzList[GrowthMonth] = []


class JobPostingGrowthResponse(BlitzResponse):
    """Result of ``signal.job_posting_growth``.

    ``found`` is ``False`` when the company is unknown: ``months`` is then empty and no record
    is charged. A known company gets its 12 months, zeros included.
    """

    found: bool | None = None
    company_linkedin_url: str | None = None
    #: The requested ISO 3166-1 alpha-2 country code, in upper case (``UK`` is read as ``GB``),
    #: or ``World`` when the count is not filtered by country.
    country_code: str | None = None
    #: One entry per month. ``count`` is the job postings of the company posted in the month,
    #: with a job location in the country when there is one. Each job counts once.
    months: BlitzList[GrowthMonth] = []


class JobPostingGrowthByJobTitleResponse(BlitzResponse):
    """Result of ``signal.job_posting_growth_by_job_title``.

    ``found`` is ``False`` when the company is unknown: ``months`` is then empty and no record
    is charged. A known company gets its 12 months, zeros included.
    """

    found: bool | None = None
    company_linkedin_url: str | None = None
    #: The requested job titles.
    job_titles: BlitzList[str] = []
    #: The requested ISO 3166-1 alpha-2 country codes, in upper case and without duplicates
    #: (``UK`` is read as ``GB``), or the one value ``World`` when the count is not filtered
    #: by country.
    country_codes: BlitzList[str] = []
    #: One entry per month. ``count`` is the job postings of the company posted in the month
    #: with one of the job titles and a job location in one of the countries. Each job counts
    #: once.
    months: BlitzList[GrowthMonth] = []
