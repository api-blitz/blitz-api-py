"""The Privacy resource: ``client.privacy``."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..._compat import TimeoutParam
from ..._pagination_async import AsyncCursorPage
from ...types.privacy import OptOut

if TYPE_CHECKING:
    from ..._client import AsyncBlitzAPI

_OPT_OUTS = "/v2/privacy/opt-outs"


class AsyncPrivacyResource:
    def __init__(self, client: AsyncBlitzAPI) -> None:
        self._client = client

    async def opt_outs(
        self,
        *,
        max_results: int | None = None,
        cursor: str | None = None,
        timeout: TimeoutParam = None,
    ) -> AsyncCursorPage[OptOut]:
        """List the opt-outs of the people your account received, newest first.

        These are the people who asked to have their data deleted or not sold or shared,
        and who were removed in the last 90 days. Each opt-out gives only the values your
        account received, as plain values: LinkedIn URLs as they are, emails trimmed and in
        lower case, phones in E.164. Put your own contacts in the same form to match them.
        Costs 0 records, and every API key can call it.

        Cursor-paginated: auto-paginates over every :class:`OptOut` when the result is
        iterated; use ``.iter_pages()`` or the ``cursor=`` arg for manual control. The page
        has no ``fair_usage`` block, so ``page.fair_usage`` is ``None``.

        Args:
            max_results: Opt-outs per page, 1 to 100 (default 50).
            cursor: The ``cursor`` of the previous page. Leave it out for the first page.
        """
        params = {"max_results": max_results, "cursor": cursor}
        return await self._client._request(
            "GET",
            _OPT_OUTS,
            body=None,
            cast_to=AsyncCursorPage[OptOut],
            params=params,
            timeout=timeout,
        )
