"""The undisputed World Chess Champions, 1886 - 2026 (19 to date).

Order and reigns follow the classical lineage (Steinitz 1886 ... Kramnik 2000, reunified 2006).
The 19th, Javokhir Sindarov, won the title from Gukesh Dommaraju in Geneva on 10 December 2026.
"""
CHAMPIONS = [
    # (number, banner name, full name, country, reigns)
    (1, "STEINITZ", "Wilhelm Steinitz", "Austria / USA", [(1886, 1894)]),
    (2, "LASKER", "Emanuel Lasker", "Germany", [(1894, 1921)]),
    (3, "CAPABLANCA", "Jose Raul Capablanca", "Cuba", [(1921, 1927)]),
    (4, "ALEKHINE", "Alexander Alekhine", "Russia / France", [(1927, 1935), (1937, 1946)]),
    (5, "EUWE", "Max Euwe", "Netherlands", [(1935, 1937)]),
    (6, "BOTVINNIK", "Mikhail Botvinnik", "Soviet Union", [(1948, 1957), (1958, 1960), (1961, 1963)]),
    (7, "SMYSLOV", "Vasily Smyslov", "Soviet Union", [(1957, 1958)]),
    (8, "TAL", "Mikhail Tal", "Soviet Union (Latvia)", [(1960, 1961)]),
    (9, "PETROSIAN", "Tigran Petrosian", "Soviet Union (Armenia)", [(1963, 1969)]),
    (10, "SPASSKY", "Boris Spassky", "Soviet Union", [(1969, 1972)]),
    (11, "FISCHER", "Bobby Fischer", "United States", [(1972, 1975)]),
    (12, "KARPOV", "Anatoly Karpov", "Soviet Union", [(1975, 1985)]),
    (13, "KASPAROV", "Garry Kasparov", "Soviet Union / Russia", [(1985, 2000)]),
    (14, "KRAMNIK", "Vladimir Kramnik", "Russia", [(2000, 2007)]),
    (15, "ANAND", "Viswanathan Anand", "India", [(2007, 2013)]),
    (16, "CARLSEN", "Magnus Carlsen", "Norway", [(2013, 2023)]),
    (17, "DING LIREN", "Ding Liren", "China", [(2023, 2024)]),
    (18, "GUKESH", "Gukesh Dommaraju", "India", [(2024, 2026)]),
    (19, "SINDAROV", "Javokhir Sindarov", "Uzbekistan", [(2026, None)]),
]
FIDE_SPLIT = "1993-2006: the title was split. FIDE champions: Karpov, Khalifman, Anand, Ponomariov, Kasimdzhanov, Topalov."


def reign_text(reigns):
    return ", ".join(f"{a}-{b if b else 'present'}" for a, b in reigns)
