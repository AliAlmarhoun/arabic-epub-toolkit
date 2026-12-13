"""A configurable metadata screen, not a copyright clearance decision."""

from datetime import date


def check_public_domain_status(death_year: int | None, *, current_year: int | None = None,
                               term_years: int = 70) -> dict:
    """Screen one author's death-year metadata using a whole-calendar-year term.

    Does not account for jurisdiction, editions, translations, or special rules.
    It neither grants rights nor blocks local processing.
    """
    year = date.today().year if current_year is None else current_year
    if not 1 <= year <= 9999 or term_years < 0:
        raise ValueError("Invalid year or term")
    if death_year is not None and not 1 <= death_year <= year:
        raise ValueError("death_year must be positive and no later than current_year")
    eligible_year = None if death_year is None else death_year + term_years + 1
    return {"status": "unknown" if death_year is None else
            "candidate_for_review" if year >= eligible_year else "within_configured_term",
            "death_year": death_year, "current_year": year, "term_years": term_years,
            "candidate_from_year": eligible_year,
            "note": "Metadata screen only. Verify jurisdiction, edition, translation, source license, and all rightsholders."}
