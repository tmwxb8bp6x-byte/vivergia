from datetime import date

from cer import CERConfig, CERMember, CERPlant, CERPOD, CERSubject
from cer.motore import allocate_shared_energy, build_cer_package, calculate_shared_energy, check_eligibility, check_primary_cabin


def demo_config() -> CERConfig:
    subject = CERSubject("cer-01", "CER Demo", "associazione", "Referente Demo", mandato_gse=True, regione="Piemonte")
    members = [CERMember(f"m-{i}", f"Membro {i}", [f"pod-{i}"]) for i in range(1, 4)]
    pods = [CERPOD(f"pod-{i}", f"m-{i}", f"IT001EDEMO{i}", "prosumer" if i == 1 else "consumatore", cabina_primaria="CP-DEMO", tensione="BT") for i in range(1, 4)]
    plants = [CERPlant("pv-new", "pod-1", 50, date(2026, 1, 1), regione="nord"), CERPlant("pv-existing", "pod-2", 10, date(2025, 1, 1), esistente=True)]
    return CERConfig("cfg-01", "CER", subject, members, pods, plants, popolazione_comune=12000, cabina_primaria_codice="CP-DEMO")


def test_shared_energy_is_hourly_minimum():
    result = calculate_shared_energy([{"timestamp": "2026-01-01T00:00", "immessa_kwh": 10, "prelevata_kwh": 6}, {"timestamp": "2026-01-01T01:00", "immessa_kwh": 3, "prelevata_kwh": 8}])
    assert result["totale_condivisa_kwh"] == 9
    assert result["ore"][0]["condivisa_kwh"] == 6


def test_primary_cabin_and_eligibility():
    config = demo_config()
    cabin = check_primary_cabin(config, {pod.id: {"codice": "CP-DEMO", "stato": "OK"} for pod in config.pod})
    assert cabin["stato"] == "OK"
    eligibility = check_eligibility(config)
    assert eligibility["stato"] == "OK"
    assert eligibility["quota_esistente"] == 10 / 60


def test_riparto_pro_rata_is_configurable():
    config = demo_config()
    result = allocate_shared_energy(config, 100, {"m-1": 50, "m-2": 25, "m-3": 25})
    assert result["stato"] == "OK"
    assert result["energia_per_membro_kwh"] == {"m-1": 50.0, "m-2": 25.0, "m-3": 25.0}


def test_package_has_versioned_rules_and_expected_incentives(tmp_path):
    config = demo_config()
    hourly = [{"timestamp": f"2026-01-01T{hour:02d}:00", "immessa_kwh": 10, "prelevata_kwh": 6} for hour in range(24)]
    report = build_cer_package(config, hourly, 100, tmp_path, {pod.id: {"codice": "CP-DEMO", "stato": "OK"} for pod in config.pod}, costo_investimento_eur=50000)
    assert report["energia"]["totale_condivisa_kwh"] == 144
    assert report["incentivi"]["tip"]["valore_eur"] == 17.28
    assert report["incentivi"]["pnrr"]["contributo_teorico_eur"] == 20000.0
    assert (tmp_path / "cer-relazione.docx").exists()
    assert (tmp_path / "cer-report.json").exists()
    assert report["versione_regole"] == "CER-M6-2026-08"
