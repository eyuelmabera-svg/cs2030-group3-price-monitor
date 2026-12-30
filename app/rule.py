from .queries import MONTHS, PAIR

# Group rule (Section B, group 3), part of the market comparison report.
QUARTERS = MONTHS + PAIR + """
SELECT to_char(m.month, 'YYYY "Q"Q') AS quarter,
       count(*) FILTER (WHERE x.price1 < x.price2) AS market1_cheaper,
       count(*) FILTER (WHERE x.price2 < x.price1) AS market2_cheaper,
       count(*) FILTER (WHERE x.price1 = x.price2) AS equal_prices,
       count(x.month) AS matched
FROM months m LEFT JOIN matched x USING (month)
GROUP BY 1 ORDER BY 1"""
