import json

from backend.pvgis import fetch_pvgis_pvcalc, riconcilia_indipendente


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return json.dumps(self.payload).encode()


def test_pvgis_response_is_parsed_and_source_is_versioned():
    body = {"outputs": {"totals": {"fixed": {"E_y": 4205219, "H(i)_y": 1609.05}}}}
    result = fetch_pvgis_pvcalc(lat=41.46, lon=13.66, kwp=3390, opener=lambda *args, **kwargs: FakeResponse(body))
    assert result["stato"] == "OK_PVGIS"
    assert result["energia_kwh_anno"] == 4205219
    assert result["versione"] == "5.3"
    assert result["parametri"]["loss"] == 14.0


def test_pontecorvo_independent_gate_stays_da_tarare_when_pvgis_differs():
    result = riconcilia_indipendente({"energia_kwh_anno": 4205219}, 6179467)
    assert result["stato"] == "DA_TARARE"
    assert result["bancabilita"] == "DISABILITATA"
    assert result["scarto_percento"] < -30
