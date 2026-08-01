# VIVERGIA — Messa online (staging/demo)
_Obiettivo: pubblicare una versione **staging/demo** per vedere la macchina funzionare online, sul dominio GoDaddy. NON è l'operatività coi clienti reali: quella attende il parere legale (Rognoni) e le conferme inDogana/doganalista._

## Regola di sicurezza n. 1 (prima di pubblicare)
Online vanno **solo dati sintetici**. **Mai** le 6 pratiche reali dei clienti (Dossena, Nata, Vercelli, Zoagli, Teatro, Scali: contengono nomi, indirizzi e POD veri). Nessun PDF/ricevuta/documento reale. Se finiscono su un URL pubblico è un problema di dati personali (GDPR).

## Passi — TERMINALE (fa il deploy)
1. **Dataset demo sintetico** (`seed_demo`): un'officina FV esente (accisa 0) + un caso assoggettato + qualche scadenza. Nessuna fixture reale. L'istanza online usa **solo** questo.
2. **Containerizza**: `Dockerfile`, `requirements.txt`, comando `uvicorn`. Variabili d'ambiente: `SECRET_KEY`, `DATABASE_URL`, `CANALE_INVIO=manuale`. Per lo staging va bene SQLite; predisponi Postgres per il futuro prod.
3. **Repo su GitHub PRIVATO**: inizializza il remote e fai push. Prima del push, riverifica con `git status`/`git ls-files` che **non** entrino PDF, pratiche, DB, storage o segreti (la `.gitignore` è già a posto). Repo **privato**, non pubblico.
4. **Deploy** su host semplice con **HTTPS automatico** e dominio custom: **Render** o **Railway** (consigliati per staging). Connetti il repo, build da Dockerfile, abilita il dominio custom.
5. **Verifica online**: healthcheck + flusso demo completo (prepara → conferma cliente → pacchetto SPID → esito) sull'URL pubblico.
6. **Protezione staging**: tieni l'accesso dietro login (già presente) o una basic-auth sul sito, così non è aperto a chiunque.
7. **Consegna a Loris/Claude**: l'URL pubblico dell'host **e** il record DNS esatto che il dominio deve puntare (CNAME e/o A record) per configurarlo su GoDaddy.

## Passi — LORIS (punta il dominio su GoDaddy)
1. Accedi a GoDaddy → dominio Vivergia → **Gestione DNS**.
2. Aggiungi/modifica il record che l'host indica (di solito: un **CNAME** per `www` verso l'host, e/o un **A record** per la root verso l'IP dell'host).
3. Salva. La propagazione richiede da minuti a qualche ora; poi l'host emette il **certificato HTTPS** in automatico.
4. I valori esatti (nome, tipo, destinazione) te li do io appena il terminale sceglie l'host e mi passa il target.

## Dopo (quando arriva il verde)
Con l'ok legale (Rognoni) + le risposte inDogana/doganalista: si passa da **staging** a **operativo** — dati reali dei clienti, canale SPID (e poi S2S automatico quando ci sono le credenziali). Prima di allora resta **demo**.
