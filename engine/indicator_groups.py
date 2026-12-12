"""Indicator groups, regions, and assembly order for the dashboard."""

GROUPS = [
    dict(
        id="valuation",
        title="Valuation",
        intro="How expensive markets look versus their own history — slow measures, not short-term forecasts.",
        ids=["cape", "sp500_trailing_pe", "cape_earnings_yield_spread", "buffett_indicator"],
    ),
    dict(
        id="rates_money",
        title="Rates & money",
        intro="Policy rates, long yields, lending costs, and how much money the system is creating.",
        ids=[
            "fed_funds",
            "ecb_deposit",
            "riksbank_policy",
            "us10y",
            "de_10y_bund",
            "se_10y_gov",
            "yield_curve",
            "mortgage_30y",
            "m2_yoy",
            "fed_balance_sheet_yoy",
        ],
    ),
    dict(
        id="inflation",
        title="Inflation",
        intro="Consumer prices and what markets imply about future inflation.",
        ids=["us_cpi_yoy", "ea_hicp_yoy", "se_cpif_yoy", "t5y5y_inflation"],
    ),
    dict(
        id="growth_jobs",
        title="Growth & jobs",
        intro="Labour markets, housing, sentiment, and leading indicators — mostly lagging or noisy.",
        ids=[
            "us_unemployment",
            "ea_unemployment",
            "se_unemployment",
            "sahm",
            "jobless_claims",
            "consumer_sentiment",
            "housing_starts",
            "oecd_cli_global",
        ],
    ),
    dict(
        id="debt",
        title="Debt",
        intro="Stock and flow of debt — who owes what, and how heavy interest and service burdens are.",
        ids=[
            "us_federal_debt_gdp",
            "us_interest_payments_gdp",
            "us_household_debt_service",
            "us_corporate_debt_gdp",
            "se_government_debt_gdp",
        ],
    ),
    dict(
        id="fear_credit",
        title="Fear & credit",
        intro="Volatility and stress in markets and corporate borrowing.",
        ids=[
            "vix",
            "nfci",
            "t10y3m_spread",
            "baa_spread",
            "rsp_spy_relative",
            "xly_xlp_relative",
            "stress_fsi",
        ],
    ),
    dict(
        id="commodities_fx",
        title="Commodities, currencies & crypto",
        intro="Energy, metals, digital assets, and exchange rates — often tied to inflation and risk appetite.",
        ids=[
            "brent_oil",
            "wti_oil",
            "gold",
            "copper_gold_ratio",
            "bitcoin",
            "dxy",
            "sek_eur",
            "sek_usd",
        ],
    ),
    dict(
        id="ai_watch",
        title="AI watch",
        intro=(
            "Evidence that AI is lifting measured productivity and investment — versus hype. "
            "Series here are slow, revised, and easy to misread; they complement, not replace, the AI infrastructure thesis."
        ),
        ids=[
            "us_productivity_yoy",
            "us_electricity_ip_yoy",
            "us_semiconductor_ip_yoy",
            "us_it_equipment_investment_yoy",
            "us_software_investment_yoy",
        ],
    ),
]

HOME_STRIP_IDS = ["cape", "vix", "us10y", "brent_oil", "gold", "bitcoin"]

REGION = {
    "cape": "US",
    "sp500_trailing_pe": "US",
    "cape_earnings_yield_spread": "US",
    "buffett_indicator": "US",
    "fed_funds": "US",
    "ecb_deposit": "Euro area",
    "riksbank_policy": "Sweden",
    "us10y": "US",
    "de_10y_bund": "Germany",
    "se_10y_gov": "Sweden",
    "yield_curve": "US",
    "mortgage_30y": "US",
    "m2_yoy": "US",
    "fed_balance_sheet_yoy": "US",
    "us_cpi_yoy": "US",
    "ea_hicp_yoy": "Euro area",
    "se_cpif_yoy": "Sweden",
    "t5y5y_inflation": "US",
    "us_unemployment": "US",
    "ea_unemployment": "Euro area",
    "se_unemployment": "Sweden",
    "sahm": "US",
    "jobless_claims": "US",
    "consumer_sentiment": "US",
    "housing_starts": "US",
    "oecd_cli_global": "Global",
    "us_federal_debt_gdp": "US",
    "us_interest_payments_gdp": "US",
    "us_household_debt_service": "US",
    "us_corporate_debt_gdp": "US",
    "se_government_debt_gdp": "Sweden",
    "vix": "US",
    "nfci": "US",
    "t10y3m_spread": "US",
    "rsp_spy_relative": "US",
    "xly_xlp_relative": "US",
    "baa_spread": "US",
    "stress_fsi": "US",
    "brent_oil": "Global",
    "wti_oil": "US",
    "gold": "Global",
    "copper_gold_ratio": "Global",
    "bitcoin": "Global",
    "dxy": "US",
    "sek_eur": "Sweden",
    "sek_usd": "Sweden",
    "us_productivity_yoy": "US",
    "us_electricity_ip_yoy": "US",
    "us_semiconductor_ip_yoy": "US",
    "us_it_equipment_investment_yoy": "US",
    "us_software_investment_yoy": "US",
}


def assemble_boxes(built: dict):
    """Order indicators by group; attach group_id and region."""
    out = []
    for g in GROUPS:
        for iid in g["ids"]:
            if iid not in built:
                continue
            box = built[iid]
            box["group_id"] = g["id"]
            box["region"] = REGION.get(iid, "")
            out.append(box)
    return out


def groups_meta():
    return [{"id": g["id"], "title": g["title"], "intro": g["intro"], "anchor": f"group-{g['id']}"} for g in GROUPS]