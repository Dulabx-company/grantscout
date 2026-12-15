"""The GrantScout home page must carry an unmissable early-access offer.

The site's early-access page (dulabx-company.github.io/early-access/) is
where the offer and the request link live; the GrantScout landing page
must surface both on first scroll — a plain-anchor section (no JS
required), honest about what is free today vs in planning, with no
invented prices, customers or testimonials.

Run with the rest of the suite: ``python -m pytest -q tests/``.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX_HTML = ROOT / "public" / "index.html"

SECTION = re.compile(r'id="early-access".*?</section>', re.S)


def _section() -> str:
    m = SECTION.search(INDEX_HTML.read_text(encoding="utf-8"))
    assert m, "index.html needs an #early-access early-access section"
    return m.group(0)


def test_early_access_section_links_offer_page_and_request_form() -> None:
    section = _section()
    assert "https://dulabx-company.github.io/early-access/" in section, (
        "early-access section must link the offer page"
    )
    assert (
        "https://github.com/Dulabx-company/dulabx-company.github.io/issues/new"
        "?title=Early%20access%20request&amp;labels=early-access" in section
    ), "early-access section must link the early-access request form"
    assert "Early access for GrantScout teams" in section


def test_early_access_section_is_csp_safe_plain_anchors() -> None:
    section = _section()
    assert not re.search(r"<script\b", section), "early-access section must not add scripts"
    assert not re.search(r"\son\w+\s*=", section), "early-access section must not use inline handlers"


def test_early_access_section_makes_no_invented_claims() -> None:
    section = _section().lower()
    # No prices, paying customers or testimonials are claimed anywhere on
    # the landing page; the copy keeps paid tiers explicitly in planning.
    assert "no prices are published yet" in section
    assert "free today" in section
    for banned in (r"\beur\b", r"\busd\b", r"\$", "testimonial", "customers ", "joined"):
        assert not re.search(banned, section), f"early-access section must not claim: {banned!r}"
