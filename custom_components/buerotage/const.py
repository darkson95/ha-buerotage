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

DEFAULTS = {
    # Land kommt aus der HA-Konfiguration, Bundesland ist optional (leer = bundesweite Feiertage)
    CONF_PRAEFIXE: ["Büro"],
    CONF_DIENST: ["Dienstreise"],
    CONF_QUOTE: 60,
    # Bürotage pro 5-Tage-Woche, die unter Soll noch als toleriert gelten
    CONF_TOLERANZ: 0.5,
    CONF_URLAUB_GANZ: ["Urlaub"],
    CONF_URLAUB_HALB: ["Urlaub Vormittag", "Urlaub Nachmittag"],
    CONF_KRANK_GANZ: ["Krank"],
    CONF_KRANK_HALB: ["Krank Vormittag", "Krank Nachmittag"],
}
