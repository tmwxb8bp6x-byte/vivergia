import json
from pathlib import Path

from backend.fv_mt_cabina import gate_mt_cabina_podenzano


BENCHMARK = Path(__file__).parents[1] / "dati" / "benchmark_fv_mt_cabina_podenzano.json"


def test_podenzano_gate_mt_cabina_coerente_con_atto_reale():
    benchmark = json.loads(BENCHMARK.read_text(encoding="utf-8"))
    result = gate_mt_cabina_podenzano({
        "potenza_kwp": 5758.56,
        "moduli_numero": 9288,
        "modulo_wp": 620,
        "tracker": True,
        "tracker_tipo_1": 370,
        "tracker_tipo_2": 34,
        "potenza_ac_kw": 5000,
        "inverter": "16 x Huawei SUN2000-330KTL-H1 + 1 x SUN2000-215KTL-H0",
        "connessione": "MT",
        "tensione_kv": "15",
        "vincolo_articolo": "142",
    })

    assert result["stato"] == "BOZZA_DA_VALIDARE"
    assert result["gate"] == "MT_CABINA_COPERTO_DA_CASO_REALE"
    assert result["benchmark"]["id"] == benchmark["meta"]["id"]
    assert result["check"]["dimensionamento_moduli"]["stato"] == "OK"
    assert result["check"]["dimensionamento_moduli"]["calcolato_kwp"] == 5758.56
    assert result["check"]["dimensionamento_dc_ac"]["stato"] == "OK"
    assert result["check"]["dimensionamento_dc_ac"]["rapporto"] == 1.152
    assert result["check"]["strutture_tracker"]["stato"] == "OK"
    assert result["check"]["connessione_mt"]["stato"] == "OK"
    assert result["check"]["vincolo_paesaggistico"]["stato"] == "OK"

    codes = {item["codice"] for item in result["checklist"]}
    assert codes == {
        "PAS_ART6_DLGS28",
        "PAESAGGISTICA_ART142",
        "CONNESSIONE_MT_CEI_016",
        "DISPOSITIVO_GENERALE_MT",
        "CABINA_CONSEGNA_MT",
        "TRASFORMATORE_MT_BT",
        "LINEA_MT_CONSEGNA",
    }
    cabina = next(item for item in result["checklist"] if item["codice"] == "CABINA_CONSEGNA_MT")
    trasformatore = next(item for item in result["checklist"] if item["codice"] == "TRASFORMATORE_MT_BT")
    assert "3 locali" in cabina["motivazione"]
    assert "2000 kVA" in trasformatore["motivazione"]
    assert {item["codice"] for item in result["residui_non_bloccanti"]} == {"TICA_STMG_STMD", "REGOLAMENTO_ESERCIZIO", "COLLAUDO_DG"}
    assert all(item["validazione"] == "BOZZA DA VALIDARE - il software non firma" for item in result["checklist"])
