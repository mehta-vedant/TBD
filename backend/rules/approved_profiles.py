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
