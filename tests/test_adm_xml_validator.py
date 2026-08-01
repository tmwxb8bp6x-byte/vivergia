from backend.validators.adm_xml import (
    ENERGIA_ELETTRICA_2021_XSD,
    XSD_CORRENTE,
    is_energia_elettrica_xml_valid,
    load_energia_elettrica_schema,
)


ADM_NS = "http://energiaelettrica.jaxb.types.controlliEEGN.accise.adm.finanze.it"


def test_schema_adm_energia_elettrica_carica():
    schema = load_energia_elettrica_schema()
    assert XSD_CORRENTE == ENERGIA_ELETTRICA_2021_XSD
    assert XSD_CORRENTE.name == "EnergiaElettrica_2021.xsd"
    assert XSD_CORRENTE.exists()
    assert schema.target_namespace == ADM_NS


def test_xml_minimo_adm_valida_contro_schema_pubblico():
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<EnergiaElettrica xmlns="{ADM_NS}">
  <Dich>
    <CodDitta>ABC12345D</CodDitta>
    <TipoSogg>L</TipoSogg>
    <CodAtt>02</CodAtt>
    <ComUffAmm>Torino</ComUffAmm>
    <ProvUffAmm>TO</ProvUffAmm>
    <IndUffAmm>Via Roma 1</IndUffAmm>
  </Dich>
  <Anno>2026</Anno>
</EnergiaElettrica>
""".encode("utf-8")
    assert is_energia_elettrica_xml_valid(xml)


def test_xml_vivergia_attuale_resta_bozza_non_adm():
    xml = b"""<?xml version="1.0" encoding="UTF-8"?>
<DichiarazioneConsumoEE anno="2026" periodo="SEM1" schema="bozza-vivergia-0.2">
  <Titolare>
    <CodiceDitta>ABC12345D</CodiceDitta>
  </Titolare>
</DichiarazioneConsumoEE>
"""
    assert not is_energia_elettrica_xml_valid(xml)
