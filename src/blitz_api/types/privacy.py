"""Response models for the Privacy resource."""

from __future__ import annotations

from ._models import BlitzList, BlitzModel

__all__ = [
    "OptOut",
]


class OptOut(BlitzModel):
    """A person your account received who asked to have their data deleted or not sold or shared.

    Only the values your account received are listed. Emails and phones come only as SHA-256
    hashes (lower-case hex): an email is trimmed and put in lower case before hashing, a phone
    is written in E.164 (``+`` and digits only), or as digits only when it was sent without a
    country code.
    """

    #: The id of this opt-out, the same on every call. Store it to skip opt-outs you applied.
    id: str | None = None
    #: The UTC day the person made the request, ``YYYY-MM-DD``.
    requested_at: str | None = None
    #: What you must do for this contact. ``delete_and_suppress``: delete the data you received
    #: and add these identifiers to your suppression list. A plain ``str``, not a ``Literal``,
    #: so a new value never breaks parsing, the same posture as ``ChangelogEntry.type``.
    action: str | None = None
    #: The person's LinkedIn profile URLs that your account received.
    linkedin_urls: BlitzList[str] = []
    #: SHA-256 (lower-case hex) of each email your account received.
    email_hashes: BlitzList[str] = []
    #: SHA-256 (lower-case hex) of each phone your account received.
    phone_hashes: BlitzList[str] = []
