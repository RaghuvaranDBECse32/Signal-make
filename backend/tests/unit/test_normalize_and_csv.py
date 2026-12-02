import pandas as pd
import pytest

from signal_core.csv_import import CsvImportError, parse_csv_bytes
from signal_core.normalize import normalize, normalize_with_report

NOW = pd.Timestamp("2026-11-26")


def test_invalid_rows_dropped_and_counted():
    df, rep = normalize_with_report(
        [("ok", "2026-01-01", 5), ("", "2026-01-01", 4), ("bad", "nope", 2), ("future", "2999-01-01", 1), ("old", "1999-01-01", 1)],
        "t", "live", now=NOW,
    )
    assert len(df) == 1 and rep.dropped_empty_text == 1 and rep.dropped_bad_date == 3


def test_ratings_out_of_range_become_missing_not_clamped():
    df, rep = normalize_with_report([("a", "2026-01-01", 9), ("b", "2026-01-02", "x"), ("c", "2026-01-03", None), ("d", "2026-01-04", 3)], "t", "live", now=NOW)
    assert df.rating.isna().sum() == 3 and rep.invalid_ratings == 2


def test_duplicates_removed_case_insensitively():
    assert len(normalize([("Hello", "2026-01-01", 5), ("hello", "2026-01-01", 5)], "t")) == 1


def test_timezones_normalised_to_naive_utc():
    df = normalize([("a", "2026-01-01T10:00:00+05:30", 5)], "t")
    assert df.date.iloc[0] == pd.Timestamp("2026-01-01 04:30:00")


def test_empty_input_returns_typed_empty_frame():
    assert normalize([], "t").empty


def csv(data, **kw):
    return parse_csv_bytes(data, max_bytes=kw.get("max_bytes", 10**6), max_rows=kw.get("max_rows", 100))


def test_csv_header_aliases_and_bom():
    df, _ = csv("\ufeffReview,Created,Stars\nGood,2026-01-01,5\n".encode())
    assert df.text.iloc[0] == "Good" and df.rating.iloc[0] == 5 and df.origin.iloc[0] == "upload"


def test_csv_rating_optional():
    df, _ = csv(b"text,date\nhello there,2026-01-01\n")
    assert df.rating.isna().all()


@pytest.mark.parametrize(
    "data,kw",
    [
        (b"", {}),
        (b"text,rating\nx,1\n", {}),
        (b"text,date\n,\n", {}),
        (b"PK\x03\x04zip", {}),
        (b"text,date\n" + b"a,2026-01-01\n" * 5, {"max_rows": 2}),
        (b"text,date\nhello,2026-01-01\n", {"max_bytes": 5}),
        (b"text,date\n\xff\xfe,2026-01-01\n", {}),
    ],
)
def test_bad_csvs_rejected_with_clear_error(data, kw):
    with pytest.raises(CsvImportError):
        csv(data, **kw)


def test_csv_injection_payload_kept_as_data():
    df, _ = csv(b'text,date\n"=HYPERLINK(""http://x"")",2026-01-01\n')
    assert df.text.iloc[0].startswith("=")  # stored verbatim; neutralised on export
