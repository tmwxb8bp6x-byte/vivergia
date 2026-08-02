"""Manifest del lotto datasheet ufficiali D2.

I PDF sono input esterni e restano fuori dal repository. Il manifest consente
di scaricarli in storage temporaneo e rigenerare il catalogo senza committare
documenti di terzi.
"""

DATASHEET_LOTTO = [
    ("module", "Trina", "Vertex S+ TSM-NEG9R.28", "https://static.trinasolar.com/sites/default/files/230531_Datasheet_Vertex%20S+_NEG9R.28_EN_2023_B_web.pdf"),
    ("module", "Jinko", "Tiger Neo JKM420-440N", "https://jinkosolarcdn.shwebspace.com/uploads/JKM420-440N-54HL4R-B-F1.3-EN.pdf"),
    ("module", "LONGi", "Hi-MO 6 LR5-54HTH", "https://static.longi.com/Hi_MO_6_Scientist_LR_5_54_HTH_435_450_M_V03_DG_21637b209b.pdf"),
    ("module", "Aiko", "Neostar 3S54 A-MCE54Mb", "https://aikosolar.com/wp-content/uploads/2024/10/Neostar-3S54_AIKO-A-MCE54Mb-460W-485W.pdf"),
    ("module", "Canadian Solar", "TOPHiKu6 CS6.2-48TD", "https://static.csisolar.com/wp-content/uploads/2022/09/19170026/CS-Datasheet-TOPHiKu6_All-Black_CS6.2-48TD_v1.4_EN.pdf"),
    ("module", "Maxeon", "Maxeon 6 SPR-MAX6", "https://static1.squarespace.com/static/6740dc6b95218e0ecdaa68f6/t/67a9566c8a14dc1edd91e66e/1785035346104/Maxeon+6+DC%2C+425-440+W.pdf"),
    ("module", "REC", "Alpha Pure-R", "https://www.recgroup.com/sites/default/files/2025-11/DS_Alpha_Pure-R_IEC_EN_AUCEC_101125_0.pdf"),
    ("module", "Peimar", "OR10H440MN (IT)", "https://www.peimar.com/datasheet/Peimar_IT_OR10H440MN%28BF%29.pdf"),
    ("module", "FuturaSun", "Silk Nova FU430MV (IT)", "https://www.futurasun.com/wp-content/uploads/2025/02/FuturaSun_108_430W_Silk-Nova-EU_IT.pdf"),
    ("module", "Sunerg", "X-Half Cut TOPCon (IT)", "https://www.sunergsolar.com/wp-content/uploads/2025/07/X-HALF-CUT-TOP-CON-Extra-UE-430-460Wp.pdf"),
    ("inverter", "Sungrow", "SH5.0-10RT-20", "https://info-support.sungrowpower.com/application/pdf/2024/01/17/DS_20240111_SH5.0_6.0_8.0_10RT-20_Datasheet_V23_EN.pdf"),
    ("inverter", "SMA", "STP 5.0-10.0-3SE-40", "https://files.sma.de/downloads/STPxx-3SE-40-DS-en-20.pdf"),
    ("inverter", "Fronius", "Symo GEN24 Plus 3-10kW", "https://www.fronius.com/en/~/downloads/Solar%20Energy/Datasheets/SE_DS_Fronius_Symo_GEN24_GEN24Plus_3_to_10_kW_EN_UK.pdf"),
    ("inverter", "SolarEdge", "Home Hub SE5-10K-RWB48", "https://knowledge-center.solaredge.com/sites/kc/files/se-solaredge-home-hub-inverter-three-phase-backup-datasheet-eng-row.pdf"),
    ("inverter", "ZCS", "1PH HYD 3000-6000 ZSS", "https://www.zcsazzurro.com/uploads/documetazione/Scheda-tecnica-ZCS-1PH-HYD-3000-6000-ZSS.pdf"),
    ("inverter", "FIMER", "UNO-DM-3.3-5.0-TL-PLUS-Q", "https://www.fimer.com/sites/default/files/FIMER_UNO-DM-3.3-4.0-4.6-5.0-TL-PLUS-Q__EN_Rev_E_1.pdf"),
    ("inverter", "Solis", "S6-EH1P(3-8)K-L-PLUS", "https://www.solisinverters.com/dataFile/2c9fafbf8d3b8bd3018d58b55ca60137"),
    ("inverter", "Growatt", "MIN 3000-7600TL-XH (US)", "https://us.growatt.com/upload/file/MIN_3000-7600TL-XH-US_Datasheet_EN_202401.pdf"),
    ("inverter", "GoodWe", "ET PLUS+ GW5-10K-ET", "https://en.goodwe.com/Ftp/EN/Downloads/Datasheet/GW_ET%20PLUS+_Datasheet-EN.pdf"),
    ("inverter", "Enphase", "IQ8 Series (US)", "https://enphase.com/sites/default/files/2021-10/IQ8-Series-DS-US.pdf"),
    ("battery", "Pylontech", "US5000", "https://www.zcsazzurro.com/uploads/documetazione/Datasheet-battery-Pylontech-US5000-EN.pdf"),
    ("battery", "Huawei", "LUNA2000-5/10/15-S0", "https://solar.huawei.com/en-GB/download?p=%2F-%2Fmedia%2FSolar%2Fattachment%2Fpdf%2Feu%2Fdatasheet%2FLUNA2000-5-15-S0.pdf"),
    ("battery", "Tesla", "Powerwall 3", "https://energylibrary.tesla.com/docs/Public/EnergyStorage/Powerwall/3/Datasheet/en-us/Powerwall-3-Datasheet.pdf"),
    ("battery", "ZCS", "HV ZBT 5K", "https://www.zcsazzurro.com/uploads/documetazione/Datasheet-battery-AZZURRO-HV-ZBT-5K-EN.pdf"),
    ("battery", "sonnen", "sonnenBatterie 10", "https://media.sonnengroup.com/dd373a24-6f4c-498b-b1a7-f222bebef369-en-download"),
]
