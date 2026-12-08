"""Curated, evidence-backed rule profiles eligible for the v1 pilot."""

import json
from pathlib import Path

from persistence.run_repository import RunRepository


_RULES_DIR = Path(__file__).resolve().parent

# This intentionally contains only profiles whose local rule snapshot is curated
# and whose governing source is known. Discovery candidates never enter here.
_BUILT_IN_PROFILES = (
    {
        "rule_set_id": "apa7-v1",
        "profile_key": "apa7",
        "display_name": "APA 7th Edition",
        "source_filename": "apa7.json",
        "source_url": "https://apastyle.apa.org/style-grammar-guidelines/paper-format",
    },
    {
        "rule_set_id": "ieee-v1",
        "profile_key": "ieee",
        "display_name": "IEEE",
        "source_filename": "ieee.json",
        "source_url": "https://journals.ieeeauthorcenter.ieee.org/wp-content/uploads/sites/7/IEEE_Reference_Guide.pdf",
    },
    {
        "rule_set_id": "vancouver-v1",
        "profile_key": "vancouver",
        "display_name": "Vancouver",
        "source_filename": "vancouver.json",
        "source_url": "https://www.icmje.org/recommendations/browse/manuscript-preparation/preparing-for-submission.html",
    },
    {
        "rule_set_id": "springer-v1",
        "profile_key": "springer",
        "display_name": "Springer",
        "source_filename": "springer.json",
        "source_url": "https://www.springer.com/gp/computer-science/lncs/forthcoming-proceedings",
    },
    {
        "rule_set_id": "chicago17-v1",
        "profile_key": "chicago",
        "display_name": "Chicago 17th Edition",
        "source_filename": "chicago.json",
        "source_url": "https://www.chicagomanualofstyle.org/tools_citationguide.html",
    },
)


def bootstrap_approved_profiles(repository: RunRepository) -> None:
    """Seed idempotent curated profiles; existing snapshots can never be overwritten."""
    for profile in _BUILT_IN_PROFILES:
        rules = json.loads((_RULES_DIR / profile["source_filename"]).read_text(encoding="utf-8"))
        repository.create_rule_profile(
            rule_set_id=profile["rule_set_id"],
            profile_key=profile["profile_key"],
            display_name=profile["display_name"],
            rules=rules,
            source_url=profile["source_url"],
        )
