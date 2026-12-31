"""
CineSport Hub — Worldwide Football Competitions Registry
======================================================
Covers European, African (Uganda, Kenya, Tanzania, South Africa, Ghana, Nigeria),
Asian, South American, North American, International, Men's and Women's competitions.
"""

from __future__ import annotations

from typing import Any

WORLDWIDE_LEAGUES: list[dict[str, Any]] = [
    # Europe - Top Leagues
    {"id": "eng.1", "name": "Premier League", "country": "England", "region": "Europe", "type": "Men", "espn_code": "eng.1"},
    {"id": "eng.2", "name": "EFL Championship", "country": "England", "region": "Europe", "type": "Men", "espn_code": "eng.2"},
    {"id": "esp.1", "name": "La Liga", "country": "Spain", "region": "Europe", "type": "Men", "espn_code": "esp.1"},
    {"id": "ita.1", "name": "Serie A", "country": "Italy", "region": "Europe", "type": "Men", "espn_code": "ita.1"},
    {"id": "ger.1", "name": "Bundesliga", "country": "Germany", "region": "Europe", "type": "Men", "espn_code": "ger.1"},
    {"id": "fra.1", "name": "Ligue 1", "country": "France", "region": "Europe", "type": "Men", "espn_code": "fra.1"},
    {"id": "por.1", "name": "Primeira Liga", "country": "Portugal", "region": "Europe", "type": "Men", "espn_code": "por.1"},
    {"id": "ned.1", "name": "Eredivisie", "country": "Netherlands", "region": "Europe", "type": "Men", "espn_code": "ned.1"},
    {"id": "tur.1", "name": "Turkish Super Lig", "country": "Turkey", "region": "Europe", "type": "Men", "espn_code": "tur.1"},

    # Africa - Key Leagues & Uganda
    {"id": "uga.1", "name": "Uganda Premier League", "country": "Uganda", "region": "Africa", "type": "Men", "espn_code": "uga.1"},
    {"id": "rsa.1", "name": "DSTV Premiership", "country": "South Africa", "region": "Africa", "type": "Men", "espn_code": "rsa.1"},
    {"id": "ken.1", "name": "Kenyan Premier League", "country": "Kenya", "region": "Africa", "type": "Men", "espn_code": "ken.1"},
    {"id": "tan.1", "name": "Tanzanian Premier League", "country": "Tanzania", "region": "Africa", "type": "Men", "espn_code": "tan.1"},
    {"id": "gha.1", "name": "Ghana Premier League", "country": "Ghana", "region": "Africa", "type": "Men", "espn_code": "gha.1"},
    {"id": "nga.1", "name": "Nigeria Premier Football League", "country": "Nigeria", "region": "Africa", "type": "Men", "espn_code": "nga.1"},

    # International & Continental
    {"id": "uefa.champions", "name": "UEFA Champions League", "country": "Europe", "region": "International", "type": "Men", "espn_code": "uefa.champions"},
    {"id": "uefa.europa", "name": "UEFA Europa League", "country": "Europe", "region": "International", "type": "Men", "espn_code": "uefa.europa"},
    {"id": "caf.champions", "name": "CAF Champions League", "country": "Africa", "region": "International", "type": "Men", "espn_code": "caf.champions"},
    {"id": "conmebol.libertadores", "name": "Copa Libertadores", "country": "South America", "region": "International", "type": "Men", "espn_code": "conmebol.libertadores"},

    # Americas & Asia
    {"id": "usa.1", "name": "MLS", "country": "United States", "region": "North America", "type": "Men", "espn_code": "usa.1"},
    {"id": "mex.1", "name": "Liga MX", "country": "Mexico", "region": "North America", "type": "Men", "espn_code": "mex.1"},
    {"id": "bra.1", "name": "Brazil Serie A", "country": "Brazil", "region": "South America", "type": "Men", "espn_code": "bra.1"},
    {"id": "arg.1", "name": "Argentina Primera Division", "country": "Argentina", "region": "South America", "type": "Men", "espn_code": "arg.1"},
    {"id": "ksa.1", "name": "Saudi Pro League", "country": "Saudi Arabia", "region": "Asia", "type": "Men", "espn_code": "ksa.1"},
    {"id": "jpn.1", "name": "J1 League", "country": "Japan", "region": "Asia", "type": "Men", "espn_code": "jpn.1"},

    # Women's Football
    {"id": "eng.w.1", "name": "FA Women's Super League", "country": "England", "region": "Europe", "type": "Women", "espn_code": "eng.w.1"},
    {"id": "usa.w.1", "name": "NWSL", "country": "United States", "region": "North America", "type": "Women", "espn_code": "usa.w.1"},
    {"id": "uefa.w.champions", "name": "UEFA Women's Champions League", "country": "Europe", "region": "International", "type": "Women", "espn_code": "uefa.w.champions"}
]


def get_all_leagues() -> list[dict[str, Any]]:
    return WORLDWIDE_LEAGUES


def get_league_by_id(league_id: str) -> Optional[dict[str, Any]]:
    for l in WORLDWIDE_LEAGUES:
        if l["id"] == league_id:
            return l
    return None
