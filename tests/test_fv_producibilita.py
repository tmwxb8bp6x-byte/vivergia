import json
from pathlib import Path

from backend.fv_producibilita import riconcilia_p50, stima_p50


def test_pontecorvo_p50_reconciles_without_reading_reference_energy():
    data = json.loads(Path("dati/benchmark_fv_pontecorvo_via064.json").read_text())
    p = data["producibilita_pvsyst"]
    plant = data["impianto"]
    estimate = stima_p50(
        kwp=plant["potenza_picco_kwp"],
        irraggiamento_effettivo_kwh_m2=p["irradiazione_effettiva_su_collettori_kwh_mq"],
        performance_ratio=p["performance_ratio_pr_perc"] / 100,
        moduli=plant["moduli"]["numero"], wp_modulo=plant["moduli"]["potenza_wp"],
        inverter=plant["inverter"]["numero"], tracker=True, azimut_gradi=0,
    )
    result = riconcilia_p50(estimate, p["energia_iniettata_rete_kwh_anno"])
    assert result["stato"] == "VALIDATO_BENCHMARK"
    assert abs(result["scarto_percento"]) < 5
    assert result["bancabilita"] == "DISABILITATA"


def test_bad_reference_is_da_tarare():
    estimate = stima_p50(kwp=100, irraggiamento_effettivo_kwh_m2=1000, performance_ratio=.8)
    assert riconcilia_p50(estimate, 100000, tolleranza=.05)["stato"] == "DA_TARARE"
