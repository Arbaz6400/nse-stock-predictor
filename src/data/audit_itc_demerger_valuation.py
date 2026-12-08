pre_demerger_itc = 481.60

# 6 January 2025: special price-discovery / opening price
special_discovery_itc = 455.60

# 6 January 2025: actual regular-session closing price
actual_ex_demerger_close = 442.65

# ITC Hotels listing prices on 29 January 2025
listing_nse_open = 180.00
listing_nse_close = 171.85

listing_bse_open = 188.00
listing_bse_close = 178.60

# Yahoo historical adjustment observed on 3 January 2025
yahoo_adjusted_itc = 463.739990

special_discovery_value = (
    pre_demerger_itc - special_discovery_itc
) * 10

closing_price_difference = (
    pre_demerger_itc - actual_ex_demerger_close
) * 10

yahoo_implied_value = (
    pre_demerger_itc - yahoo_adjusted_itc
) * 10

print("=" * 65)
print("ITC HOTELS DEMERGER VALUATION AUDIT")
print("=" * 65)

print(f"3 Jan ITC close:                 Rs {pre_demerger_itc:.2f}")
print(f"6 Jan discovery/open price:      Rs {special_discovery_itc:.2f}")
print(f"6 Jan regular-session close:     Rs {actual_ex_demerger_close:.2f}")

print(f"\nSpecial discovery implied value: Rs {special_discovery_value:.2f}")
print(f"Close-price difference:          Rs {closing_price_difference:.2f}")

print(f"\nYahoo adjusted ITC price:        Rs {yahoo_adjusted_itc:.6f}")
print(f"Yahoo implied value:             Rs {yahoo_implied_value:.2f}")

print("\nITC HOTELS LISTING PRICES")
print(f"NSE open:                        Rs {listing_nse_open:.2f}")
print(f"NSE close:                       Rs {listing_nse_close:.2f}")
print(f"BSE open:                        Rs {listing_bse_open:.2f}")
print(f"BSE close:                       Rs {listing_bse_close:.2f}")

print("\nCOMPARISONS")
print(
    "Yahoo vs special discovery:",
    f"Rs {yahoo_implied_value - special_discovery_value:.2f}"
)
print(
    "Yahoo vs BSE listing close:",
    f"Rs {yahoo_implied_value - listing_bse_close:.2f}"
)

print("\nCONCLUSION")
print("These are different valuation observations.")
print("None alone establishes the correct total-return adjustment.")