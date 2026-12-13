# Adzuna country code -> that market's currency. A documented lookup, NOT a conversion.
# Unlisted countries fail validation; confirm the list against Adzuna's docs.
COUNTRY_CURRENCY = {
    "gb": "GBP", "us": "USD", "in": "INR", "au": "AUD", "ca": "CAD", "de": "EUR",
    "fr": "EUR", "nl": "EUR", "at": "EUR", "be": "EUR", "es": "EUR", "it": "EUR",
    "pl": "PLN", "br": "BRL", "mx": "MXN", "nz": "NZD", "sg": "SGD", "za": "ZAR", "ch": "CHF",
}
SENIORITY_WORDS = {"junior", "jr", "senior", "sr", "lead", "principal", "staff",
                   "intern", "entry", "mid", "level", "entry-level", "mid-level"}