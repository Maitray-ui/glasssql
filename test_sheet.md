# Test sheet (answers I computed myself with plain SQL)
1. Total sales by year: 2003=3516979.54, 2004=4724162.60, 2005=1791486.71
2. Top 3 product lines by sales: Classic Cars 3919615.66, Vintage Cars 1903150.84, Motorcycles 1166388.34
3 (verified). Distinct orders by country: USA 112, France 37, Spain 36, Australia 19, UK 13
4 (verified). Top customer: Euro Shopping Channel 912294.11, then Mini Gifts Distributors Ltd. 654858.06, then Australian Collectors, Co. 200995.41
--- Verified hard results (v1 prompt) ---
H1 correct. H2 correct. H4 correct (307 orders, avg 32679.57).
H5 ambiguous: Planes by pct growth 84.6%, but Classic Cars biggest absolute gain 277472.
H3 partial (silent assumption). H6 fail (partial-year plus relative date).
v1 score: 10/12 clean. Pattern: silent assumptions and missing data context.
