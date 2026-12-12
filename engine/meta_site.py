"""Source of truth for site meta.json glossary and adjust-slider labels (reproduced by build_site_data)."""

GLOSSARY = {
    "TWR": "Time-weighted return: how the strategy performed, ignoring when you added money (chain of daily returns).",
    "XIRR": "Money-weighted return (IRR): the annualised return that matches your deposits and the current value.",
    "drawdown trigger": "Volatility-scaled drop level: how far an ETF must fall from its 52-week high before a tranche buy fires.",
    "tranche": "A slice of a buy, fired in steps when losses are large \u2014 never the full amount at once.",
    "overflow": "Extra sleeve in the cheapest-valued small-cap regions when the reserve is full.",
    "valuation dial": "How much stays in stocks vs cash-like reserve, from regional expensiveness vs history.",
    "benchmark": "The comparison portfolio: global stock ETF with the same monthly savings.",
}

# Override labels/detail on adjustable params by id (merged into portfolio.config adjustable).
ADJUSTABLE_LABEL_OVERRIDES = {
    "trigger_base_drop": {
        "label": "How far prices must fall before we start buying",
        "detail": "Drop-trigger base (%), scaled by volatility",
    },
}