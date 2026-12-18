"""Prior identities for 2011 class diagnostics only. See docs/identity07.md.

Keys use the reconstructed ballot spelling. Dates are contest dates, never
inferred publication times. A missing key means unknown history.
"""

_RETURN = ("incumbent", "2007-03-24")
_LOSS = ("challenger", "2007-03-24")

# NSWEC 2007 Assembly candidate index, including previously endorsed losers.
MATCHES = {
    ("Balmain", "WARD Jane"): _LOSS,
    ("Dubbo", "FARDELL Dawn"): _RETURN,
    ("Granville", "GARRARD Paul"): _LOSS,
    ("Hornsby", "GALLAGHER Mick"): _LOSS,
    ("Lake Macquarie", "PIPER Greg"): _RETURN,
    ("Macquarie Fields", "ALLEN Mick"): _LOSS,
    ("Macquarie Fields", "FRASER Nola"): _LOSS,
    ("Maitland", "TRANTER Kellie"): _LOSS,
    ("Miranda", "BRETT John"): _LOSS,
    ("Newcastle", "HOLT Noel"): _LOSS,
    ("Newcastle", "TATE John"): _LOSS,
    ("Northern Tablelands", "TORBAY Richard"): _RETURN,
    ("Orange", "DAVIS John"): _LOSS,
    ("Riverstone", "PETTITT Tony"): _LOSS,
    ("Ryde", "TAGG Vic"): _LOSS,
    ("Sydney", "MOORE Clover"): _RETURN,
    ("Tamworth", "DRAPER Peter"): _RETURN,
    # NSWEC Port Macquarie by-election report, pp 14, 16 and 37.
    ("Port Macquarie", "BESSELING Peter"): ("incumbent", "2008-10-18"),
}
