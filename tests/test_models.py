"""Tests that the hand-written response models match the API's example shapes."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from blitz_api import CursorPage, PageNumberPage
from blitz_api.types import (
    ChangelogEntry,
    ChangelogResponse,
    Company,
    CompanyDistributionByCountryResponse,
    CompanyDistributionByDepartmentResponse,
    CompanyEnrichmentResponse,
    CompanyMatchResponse,
    CurrentDateResponse,
    DomainToLinkedinResponse,
    Education,
    EmailEnrichmentResponse,
    EmailToPersonResponse,
    Experience,
    FeedbackResponse,
    Job,
    KeyInfo,
    LinkedinToDomainResponse,
    MxRecord,
    OptOut,
    Person,
    PersonEnrichmentResponse,
    PersonMatchResponse,
    PhoneEnrichmentResponse,
    PhoneToPersonResponse,
    SearchLimit,
    TamByJobsMatch,
    TamByPeopleMatch,
    WaterfallIcpResponse,
)
from tests import data


def test_key_info_parses() -> None:
    info = KeyInfo.model_validate(data.KEY_INFO)
    assert info.valid is True
    assert info.records_remaining == 99.5
    assert info.max_requests_per_seconds == 5
    assert info.allowed_apis == ["/enrichment/email", "/search/people"]
    assert info.active_plans[0].name == "Unlimited Leads"
    assert [type(limit) for limit in info.limits] == [SearchLimit, SearchLimit]
    assert [
        (limit.path, limit.max_results_per_page, limit.max_results_total) for limit in info.limits
    ] == [("/search/people", 50, 50000), ("/jobs/search", 100, "unlimited")]


def test_key_info_parses_unlimited_records() -> None:
    # Unlimited plans return the literal "unlimited" for the record/rate fields.
    info = KeyInfo.model_validate(data.KEY_INFO_UNLIMITED)
    assert info.records_remaining == "unlimited"
    assert info.max_requests_per_seconds == "unlimited"
    # A response without ``limits`` still parses, to an empty list.
    assert info.limits == []


def test_key_info_fair_usage_has_no_rate_limit() -> None:
    # key-info is the one /v2 endpoint that is not rate limited, so the API omits
    # fair_usage.rate_limit there.
    info = KeyInfo.model_validate(data.KEY_INFO)
    assert info.fair_usage is not None
    assert info.fair_usage.records_used == 0
    assert info.fair_usage.request_id == "019bae09-0055-7441-b2ea-16086e499219"
    assert info.fair_usage.rate_limit is None


def test_fair_usage_parses_on_a_flat_response() -> None:
    resp = PhoneEnrichmentResponse.model_validate(data.PHONE_ENRICHMENT)
    assert resp.fair_usage is not None
    assert resp.fair_usage.records_used == 3
    assert resp.fair_usage.records_remaining == 9913547
    assert resp.fair_usage.next_reset_at == "2026-09-29T10:25:23.155Z"
    assert resp.fair_usage.rate_limit is not None
    assert resp.fair_usage.rate_limit.requests_per_second == 100
    assert resp.fair_usage.rate_limit.remaining_this_second == 97


def test_fair_usage_parses_on_a_page() -> None:
    # Pages carry the usage block of the request that fetched them.
    page = CursorPage[Person].model_validate(data.PEOPLE_SEARCH)
    assert page.fair_usage is not None
    assert page.fair_usage.records_used == 3


def test_opt_outs_page_parses_without_fair_usage() -> None:
    # The spec's 200 schema for /v2/privacy/opt-outs has no fair_usage block.
    page = CursorPage[OptOut].model_validate(data.OPT_OUTS)
    [opt_out] = page.results
    assert opt_out.action == "delete_and_suppress"
    assert opt_out.requested_at == "2026-11-06"
    assert opt_out.emails == ["jane.doe@example.com"]
    assert opt_out.phones == ["+33612345678"]
    assert page.cursor is None
    assert page.fair_usage is None
    assert "email_hashes" not in OptOut.model_fields
    assert "phone_hashes" not in OptOut.model_fields
    # A missing or null list reads as [], like every other list.
    sparse = OptOut.model_validate({"id": "x", "phones": None})
    assert sparse.phones == []
    assert sparse.emails == []
    assert sparse.linkedin_urls == []


def test_feedback_response_has_no_fair_usage() -> None:
    # The spec's 200 schema for /v2/feedback lists only success and message, so the model
    # is a plain BlitzModel and does not declare fair_usage.
    resp = FeedbackResponse.model_validate(data.FEEDBACK)
    assert resp.success is True
    assert resp.message == "Thanks, your feedback has been sent to the Blitz team."
    assert set(FeedbackResponse.model_fields) == {"success", "message"}


def test_person_match_matched() -> None:
    resp = PersonMatchResponse.model_validate(data.PERSON_MATCH)
    assert resp.status == "matched"
    assert resp.match is not None
    assert resp.match.confidence == 0.96
    assert resp.match.location is not None
    assert resp.match.location.state_code == "MI"
    assert [(e.company_name, e.job_title) for e in resp.match.past_experiences] == [
        ("Acme", "Contrôleuse de gestion")
    ]
    assert resp.candidates == []
    assert resp.fair_usage is not None
    assert resp.fair_usage.records_used == 1


def test_company_match_ambiguous_has_no_match_and_hq_locations() -> None:
    resp = CompanyMatchResponse.model_validate(data.COMPANY_MATCH_AMBIGUOUS)
    assert resp.status == "ambiguous"
    assert resp.match is None
    assert len(resp.candidates) == 1
    location = resp.candidates[0].location
    assert location is not None
    assert location.state == "Uttar Pradesh"
    assert location.country_name == "India"
    assert location.model_extra == {}


def test_fair_usage_absent_is_none() -> None:
    # Responses predating the fair_usage rollout (and the public changelog) omit it.
    resp = CurrentDateResponse.model_validate(data.CURRENT_DATE)
    assert resp.fair_usage is None


def test_people_search_parses_nested_person() -> None:
    resp = CursorPage[Person].model_validate(data.PEOPLE_SEARCH)
    assert resp.total_results == 14337505
    person = resp.results[0]
    assert person.full_name == "Beulah Lee"
    assert person.location is not None
    assert person.location.country_code == "US"
    assert person.location.postal_code == "94089"
    assert person.location.street_address == "1600 Amphitheatre Parkway"
    # A multi-entry ``experiences[]`` parses in payload order. How many positions the
    # API puts there is an endpoint concern, not a model one — see ``Person.experiences``.
    assert [e.company_name for e in person.experiences] == ["Google", "Stripe"]
    exp = person.experiences[0]
    assert exp.job_location is not None
    assert exp.job_location.city == "Sunnyvale"
    assert exp.job_contract_type == "Full-time"
    assert exp.job_work_arrangement == "Hybrid"
    # Months in each position, current and past. Asserted against the model too:
    # ``extra="allow"`` would keep the value even if the field were not declared.
    assert [e.job_duration_months for e in person.experiences] == [20, 26]
    assert "job_duration_months" in Experience.model_fields
    # ``None``: no start date, or a past position with no end date.
    assert Experience.model_validate({"job_duration_months": None}).job_duration_months is None
    with pytest.raises(ValidationError):
        Experience.model_validate({"job_duration_months": "twenty"})
    # The field of study is folded into ``degree``; there is no ``field_of_study``.
    assert person.education[0].degree == "Bachelor of Science, Computer Science"
    assert person.education[0].school_name == "Stanford University"
    # Asserted against the model, not the fixture: ``extra="allow"`` means a ``hasattr``
    # check would pass merely because this payload omits the key, and would fail (by
    # design) the day the API sends a stray one.
    assert "field_of_study" not in Education.model_fields
    assert person.certifications[0].authority == "Google"
    # Kept on the model, but the API always sends null now.
    assert person.profile_picture_url is None


def test_person_coerces_null_lists_to_empty() -> None:
    person = Person.model_validate(data.PERSON_NULL_LISTS)
    assert person.experiences == []
    assert person.education == []
    assert person.skills == []
    assert person.certifications == []


def test_company_search_parses() -> None:
    resp = CursorPage[Company].model_validate(data.COMPANY_SEARCH)
    company = resp.results[0]
    assert company.name == "Google"
    assert company.linkedin_id == 1441
    assert company.hq is not None
    assert company.hq.region == "NORAM"
    assert company.specialties == ["search", "cloud"]


def test_company_coerces_null_lists_to_empty() -> None:
    # ``specialties`` is a ``BlitzList``, so the caller never needs a ``None`` guard. (``mx`` is
    # the one nullable list that is deliberately *not* coerced -- see the test below.)
    company = Company.model_validate(data.COMPANY_NULL_LISTS)
    assert company.specialties == []


def test_company_revenue_range_parses_and_keeps_null() -> None:
    assert "revenue_range" in Company.model_fields
    resp = CursorPage[Company].model_validate(data.COMPANY_SEARCH)
    assert resp.results[0].revenue_range == "$10M-$50M"
    # ``None`` is "band unknown".
    assert Company.model_validate({"revenue_range": None}).revenue_range is None


def test_company_mx_keeps_null_and_empty_distinct() -> None:
    # The API gives the two cases different meanings: null = no MX data for the domain yet,
    # [] = the domain takes no mail. A ``BlitzList`` would coerce null to [] and erase that, so
    # ``mx`` is a plain ``list | None``.
    assert Company.model_validate({"mx": None}).mx is None
    assert Company.model_validate({"mx": []}).mx == []
    assert Company.model_validate({}).mx is None  # absent: every non-enrichment endpoint


def test_employee_finder_is_page_paginated() -> None:
    resp = PageNumberPage[Person].model_validate(data.EMPLOYEE_FINDER)
    assert resp.page == 1
    assert resp.total_pages == 1285
    assert resp.results[0].first_name == "Beulah"


def test_job_search_parses_nested_job() -> None:
    resp = CursorPage[Job].model_validate(data.JOB_SEARCH)
    assert resp.total_results == 4821
    job = resp.results[0]
    assert job.title == "Growth Marketing Manager, SMB Ads"
    assert job.company_name == "OpenAI"
    # The API emits a space-separated timestamp with an offset, not ISO-8601.
    assert job.date_posted == "2026-07-08 23:00:07+02"
    assert job.location is not None
    assert job.location.city == "San Francisco"
    assert job.location.country_code == "US"


def test_company_jobs_parses() -> None:
    resp = CursorPage[Job].model_validate(data.COMPANY_JOBS)
    assert resp.total_results == 37
    assert resp.results[0].company_linkedin_url == "https://www.linkedin.com/company/openai"


def test_person_enrichment_parses() -> None:
    resp = PersonEnrichmentResponse.model_validate(data.PERSON_ENRICHMENT)
    assert resp.found is True
    assert resp.person is not None
    assert resp.person.full_name == "Beulah Lee"
    assert len(resp.person.experiences) == 2
    assert resp.fair_usage is not None
    assert resp.fair_usage.records_used == 3


def test_tam_by_people_match_parses() -> None:
    match = TamByPeopleMatch.model_validate(data.TAM_BY_PEOPLE["results"][0])
    assert match.matched_people == 27
    assert match.company is not None
    assert match.company.name == "Google"


def test_tam_by_people_page_parses_without_total_results() -> None:
    resp = CursorPage[TamByPeopleMatch].model_validate(data.TAM_BY_PEOPLE)
    assert resp.results[0].matched_people == 27
    assert resp.cursor == "example_cursor_tam_people_p2"
    assert resp.total_results is None


def test_tam_by_jobs_match_parses() -> None:
    match = TamByJobsMatch.model_validate(data.TAM_BY_JOBS["results"][0])
    assert match.matched_jobs == 7
    assert match.company is not None
    assert match.company.name == "Google"


def test_tam_by_jobs_page_parses_without_total_results() -> None:
    resp = CursorPage[TamByJobsMatch].model_validate(data.TAM_BY_JOBS)
    assert resp.results[0].matched_jobs == 7
    assert resp.results[0].company is not None
    assert resp.results[0].company.name == "Google"
    assert resp.cursor == "example_cursor_tam_p2"
    # The TAM envelope carries no total_results (unlike the search/jobs envelopes).
    assert resp.total_results is None


def test_changelog_parses_as_top_level_array() -> None:
    resp = ChangelogResponse.model_validate(data.CHANGELOG)
    entries = resp.root
    assert len(entries) == 2
    assert entries[0].type == "feature"
    assert entries[0].title == "Added the company TAM-by-jobs endpoint"
    assert entries[0].affected_endpoints == ["/v2/company/tam-by-jobs"]
    assert entries[0].links[0].url == "https://docs.blitz-api.ai/changelog"
    # List fields absent on the second entry coerce to [] (always iterable),
    # matching the TS SDK; `body` (a scalar) stays None.
    assert entries[1].body is None
    assert entries[1].affected_endpoints == []
    assert entries[1].links == []


def test_changelog_entry_coerces_null_and_absent_lists() -> None:
    # A null body and an absent body both parse to None (the field is `str | None`).
    assert ChangelogEntry.model_validate({"title": "x", "body": None}).body is None
    assert ChangelogEntry.model_validate({"title": "x"}).body is None
    # A null OR absent list coerces to [] (parity with the TS SDK's blitzList), so
    # `for link in entry.links` never crashes on the API's `null`-for-empty-list.
    null_lists = ChangelogEntry.model_validate(
        {"title": "x", "links": None, "affected_endpoints": None}
    )
    assert null_lists.links == []
    assert null_lists.affected_endpoints == []
    assert ChangelogEntry.model_validate({"title": "x"}).links == []
    # `type` stays a loose string (forward-compat), not an enum.
    assert ChangelogEntry.model_validate({"type": "something-new"}).type == "something-new"


def test_waterfall_icp_wraps_person_with_tier() -> None:
    resp = WaterfallIcpResponse.model_validate(data.WATERFALL_ICP)
    # Top-level fields the live API returns (previously only ``results`` was typed).
    assert resp.company_linkedin_url == "https://www.linkedin.com/company/openai"
    assert resp.max_results == 1
    assert resp.results_length == 1
    match = resp.results[0]
    assert match.icp == 1
    assert match.ranking == 1
    assert match.person is not None
    assert match.person.full_name == "Beulah Lee"


def test_email_enrichment_parses() -> None:
    resp = EmailEnrichmentResponse.model_validate(data.EMAIL_ENRICHMENT)
    assert resp.found is True
    assert resp.email == "antoine@blitz-agency.com"
    assert resp.all_emails[0].email_domain == "blitz-agency.com"
    # ``mx`` at the top level and on each candidate (the changelog only mentions
    # ``enrichment.company``; the spec also returns it here).
    assert resp.mx is not None and resp.mx[0].host == "aspmx.l.google.com"
    assert resp.all_emails[0].mx is not None and resp.all_emails[0].mx[0].priority == 1


def test_email_enrichment_mx_is_none_when_not_resolved() -> None:
    # "Null when not resolved": must stay None, not become [].
    resp = EmailEnrichmentResponse.model_validate({"found": False, "email": None, "mx": None})
    assert resp.mx is None


def test_phone_enrichment_parses() -> None:
    resp = PhoneEnrichmentResponse.model_validate(data.PHONE_ENRICHMENT)
    assert resp.found is True
    assert resp.phone == "+1234567890"


def test_email_to_person_parses() -> None:
    resp = EmailToPersonResponse.model_validate(data.EMAIL_TO_PERSON)
    assert resp.person is not None
    assert resp.person.linkedin_url == "https://www.linkedin.com/in/beulah-lee"


def test_phone_to_person_parses() -> None:
    resp = PhoneToPersonResponse.model_validate(data.PHONE_TO_PERSON)
    assert resp.person is not None


def test_company_enrichment_parses() -> None:
    resp = CompanyEnrichmentResponse.model_validate(data.COMPANY_ENRICHMENT)
    assert resp.company is not None
    assert resp.company.domain == "google.com"
    assert resp.company.mx is not None
    assert [(r.priority, r.host) for r in resp.company.mx] == [
        (1, "aspmx.l.google.com"),
        (5, "alt1.aspmx.l.google.com"),
    ]
    assert isinstance(resp.company.mx[0], MxRecord)


def test_domain_to_linkedin_parses() -> None:
    resp = DomainToLinkedinResponse.model_validate(data.DOMAIN_TO_LINKEDIN)
    assert resp.company_linkedin_url == "https://www.linkedin.com/company/blitz-api"
    assert resp.company_name == "Blitz"
    assert resp.other[0].company_name == "Blitz Other"


def test_linkedin_to_domain_parses() -> None:
    resp = LinkedinToDomainResponse.model_validate(data.LINKEDIN_TO_DOMAIN)
    assert resp.email_domain == "blitz-agency.com"


def test_current_date_parses() -> None:
    resp = CurrentDateResponse.model_validate(data.CURRENT_DATE)
    assert resp.timestamp == 1736385600
    assert resp.timezone == "America/New_York"


def test_country_distribution_parses() -> None:
    resp = CompanyDistributionByCountryResponse.model_validate(data.COUNTRY_DISTRIBUTION)
    assert resp.total_employees == 1234
    assert resp.distribution[0].country == "US"
    assert resp.distribution[0].count == 900
    assert resp.distribution[0].percentage_ratio == 72.93
    # Employees whose country couldn't be determined fall in the "unknown" bucket.
    assert resp.distribution[-1].country == "unknown"
    assert resp.found is True


def test_department_distribution_parses() -> None:
    resp = CompanyDistributionByDepartmentResponse.model_validate(data.DEPARTMENT_DISTRIBUTION)
    assert resp.total_employees == 1234
    assert resp.distribution[0].department == "Engineering"
    assert resp.distribution[0].count == 320
    assert resp.distribution[0].percentage_ratio == 25.93
    assert resp.distribution[-1].department == "Other"
    assert resp.found is True


def test_distribution_parses_found_false_without_the_other_keys() -> None:
    # ``found: false`` (unknown company / no current employees, 0 records billed): the
    # fields the model carries beyond ``found`` stay at their empty defaults.
    for model in (CompanyDistributionByCountryResponse, CompanyDistributionByDepartmentResponse):
        resp = model.model_validate({"found": False})
        assert resp.found is False
        assert resp.total_employees is None
        assert resp.distribution == []


def test_forward_compatible_unknown_fields_preserved() -> None:
    # A field the SDK doesn't model yet must not break validation.
    payload = {**data.PHONE_ENRICHMENT, "confidence_score": 0.97}
    resp = PhoneEnrichmentResponse.model_validate(payload)
    assert resp.phone == "+1234567890"
    assert resp.model_extra == {"confidence_score": 0.97}


def test_forward_compatible_unknown_nested_fields_preserved() -> None:
    payload = {
        "found": True,
        "person": {"full_name": "X", "new_nested_field": {"a": 1}},
    }
    resp = EmailToPersonResponse.model_validate(payload)
    assert resp.person is not None
    assert resp.person.model_extra == {"new_nested_field": {"a": 1}}
