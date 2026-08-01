from backend.stress_cases import (
    PA_BUILDING_TYPES,
    generate_stress_cases,
    run_adversarial_fuzzer,
    run_property_tests,
    run_stress_test,
)


def test_generatore_stress_deterministico_copre_fasce_periodi_e_casi_limite():
    cases = generate_stress_cases(120, seed=20260801)

    assert [case.key for case in cases[:6]] == [
        "edge-potenza-esatta-20",
        "edge-produzione-zero",
        "edge-immessa-maggiore-prodotta",
        "edge-mesi-mancanti",
        "edge-valori-estremi-600kwp",
        "edge-accumulo-senza-produzione",
    ]
    assert {case.hardware.fascia_kw for case in cases} >= {
        "sotto_soglia",
        "20-50",
        "50-100",
        "100-200",
        "200-500",
        ">500",
    }
    assert {case.periodo for case in cases} == {"ANNO", "SEM1", "SEM2"}
    assert {case.hardware.tipo_edificio_pa for case in cases} >= {profile.name for profile in PA_BUILDING_TYPES}
    assert any(case.regime_fiscale == "assoggettato" for case in cases)


def test_stress_runner_verifica_motore_xml_invarianti_e_blocchi(tmp_path):
    report = run_stress_test(180, seed=20260801, xml_dir=tmp_path)

    assert report.generated_cases == 180
    assert report.failed == 0
    assert report.ok_totale == 180
    assert report.blocked_attesi >= 4
    assert report.annual_xml_validated > 0
    assert report.semestrale_xml_provvisorio > 0
    assert report.fv_esente_ok > 0
    assert report.assoggettati_ok > 0
    assert report.sotto_soglia_non_dovuta > 0
    assert set(report.by_tipo_edificio_pa) >= {profile.name for profile in PA_BUILDING_TYPES}
    assert all(stats["generated"] == stats["passed"] + stats["blocked_attesi"] for stats in report.by_tipo_edificio_pa.values())


def test_fuzzer_avversariale_blocca_input_malformati_senza_crash(tmp_path):
    report = run_adversarial_fuzzer(120, seed=20260801, xml_dir=tmp_path)

    assert report.failed == 0
    assert report.ok_totale == 120
    assert report.blocked > 0


def test_property_runner_verifica_invarianti_su_input_arbitrari_validi(tmp_path):
    report = run_property_tests(120, seed=20260801, xml_dir=tmp_path)

    assert report.failed == 0
    assert report.ok_totale == 120
    assert report.valid_calculated == 120
    assert report.annual_xml_validated > 0
    assert report.semestrale_xml_provvisorio > 0
