from pathlib import Path

from backend.legal_documents import all_documents


def test_guardia_testi_legali():
    expected = {
        "privacy": "privacy_cookie_policy.txt",
        "termini": "termini_condizioni.txt",
        "dpa": "dpa_art28.txt",
        "contratto-professionista": "contratto_professionista.txt",
    }
    documents = all_documents()
    assert set(documents) == set(expected)
    for key, filename in expected.items():
        assert (Path(__file__).parents[1] / "testi_legali" / filename).is_file()
        assert documents[key].version.startswith("m6-")
