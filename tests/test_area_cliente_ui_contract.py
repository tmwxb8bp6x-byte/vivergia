from pathlib import Path


AREA_CLIENTI = Path(__file__).resolve().parents[1] / "area-clienti.html"


def test_area_cliente_usa_api_reale_e_flusso_spid():
    html = AREA_CLIENTI.read_text(encoding="utf-8")

    assert "/auth/login" in html
    assert "/clienti/'+TITOLARE_ID+'/dashboard" in html
    assert "/dichiarazioni/'+p.id+'/calcola" in html
    assert "/dichiarazioni/'+p.id+'/invia-al-cliente" in html
    assert "/dichiarazioni/'+cur.id+'/ricevuta" in html
    assert "/dichiarazioni/'+cur.id+'/esito" in html
    assert "/dichiarazioni/'+cur.id+'/pacchetto-spid" in html

    assert 'data-testid="prepare-case"' in html
    assert 'data-testid="download-spid-package"' in html
    assert 'data-testid="receipt-upload"' in html
    assert 'data-testid="spid-send"' in html
    assert 'data-testid="schedule-card"' in html
    assert 'data-testid="schedule-list"' in html
    assert "dashboard.scadenzario" in html


def test_area_cliente_messaggio_fv_adempimento_non_imposta():
    html = AREA_CLIENTI.read_text(encoding="utf-8")

    assert "ADEMPIMENTO OBBLIGATORIO" in html
    assert "SCADENZA" in html
    assert "accisa dovuta" in html
    assert "Dichiarazione obbligatoria" in html
    assert "gestita nei termini" in html
    assert "var pratiche" not in html
    assert "dati finti" not in html.lower()
