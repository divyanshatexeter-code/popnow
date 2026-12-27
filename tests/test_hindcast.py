import pytest

from scripts.hindcast_uk import anchor_for


@pytest.mark.parametrize("month, nation, track, want", [
    ("2021-03", "England", "recent", 2020),
    ("2021-06", "England", "recent", 2020),      # June itself is never its own start
    ("2021-07", "England", "recent", 2021),
    ("2026-11", "England", "published", 2024),   # mid-2025 came out on 1 December 2026
    ("2026-12", "England", "published", 2025),
    ("2026-08", "Scotland", "published", 2023),  # mid-2024 came out on 1 September 2026
    ("2026-09", "Scotland", "published", 2024),
    ("2026-12", "Scotland", "recent", 2024),     # nothing newer exists
])
def test_start_year(month, nation, track, want):
    last = 2024 if nation == "Scotland" else 2025
    assert anchor_for(month, nation, track, last) == want
