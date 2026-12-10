"""Konstanten der Integration Bürotage."""

DOMAIN = "buerotage"

CONF_ARBEIT = "arbeit_kalender"
CONF_LAND = "land"
CONF_BUNDESLAND = "bundesland"
CONF_PRAEFIXE = "buero_praefixe"
CONF_DIENST = "dienstreise_praefixe"
CONF_URLAUB_GANZ = "urlaub_ganz"
CONF_URLAUB_HALB = "urlaub_halb"
CONF_KRANK_GANZ = "krank_ganz"
CONF_KRANK_HALB = "krank_halb"
CONF_QUOTE = "quote_standard"
CONF_TOLERANZ = "toleranz_tage"
CONF_WOCHENTAGE = "wochentage"
CONF_FREI_GANZ = "frei_ganz"
CONF_FREI_HALB = "frei_halb"

DEFAULTS = {
    # Land kommt aus der HA-Konfiguration, Bundesland ist optional (leer = bundesweite Feiertage)
    CONF_PRAEFIXE: ["Büro"],
    CONF_DIENST: ["Dienstreise"],
    CONF_QUOTE: 60,
    # Bürotage pro Arbeitswoche, die unter Soll noch als toleriert gelten
    CONF_TOLERANZ: 0.5,
    CONF_URLAUB_GANZ: ["Urlaub"],
    CONF_URLAUB_HALB: ["Urlaub Vormittag", "Urlaub Nachmittag"],
    CONF_KRANK_GANZ: ["Krank"],
    CONF_KRANK_HALB: ["Krank Vormittag", "Krank Nachmittag"],
    CONF_WOCHENTAGE: ["mon", "tue", "wed", "thu", "fri"],
    # Freie Tage der Firma: MM-TT (jedes Jahr) oder JJJJ-MM-TT (einmalig)
    CONF_FREI_GANZ: [],
    CONF_FREI_HALB: [],
}
