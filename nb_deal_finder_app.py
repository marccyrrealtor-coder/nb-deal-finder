# NB Real Estate Deal Finder — PRO UI VERSION

import pandas as pd
import requests
import sys

URL = "https://api2.realtor.ca/Listing.svc/PropertySearch_Post"

INTEREST_RATE = 0.05
DOWN_PAYMENT = 0.2
AMORTIZATION_YEARS = 25
RENO_BUDGET = 40000

KEYWORDS = ["handyman","fixer","needs work","investor","as-is","renovation","tlc"]

def estimate_rent(price):
    return price * 0.008

def mortgage_payment(price):
    loan = price * (1 - DOWN_PAYMENT)
    monthly_rate = INTEREST_RATE / 12
    n = AMORTIZATION_YEARS * 12
    return loan * (monthly_rate * (1 + monthly_rate)**n) / ((1 + monthly_rate)**n - 1)

def get_comps(target_price, all_prices):
    comps = [p for p in all_prices if 0.75 * target_price <= p <= 1.25 * target_price]
    return comps if len(comps) >= 3 else None

def calculate_arv(price, comps, description):
    if comps:
        avg = sum(comps) / len(comps)
    else:
        avg = price * 1.3

    if any(k in str(description).lower() for k in KEYWORDS):
        avg *= 1.1

    return avg

def flip_profit(price, arv):
    costs = price * 0.08
    return arv - (price + RENO_BUDGET + costs)

def fetch_listings():
    payload = {
        "CultureId": 1,
        "ApplicationId": 1,
        "PropertySearchTypeId": 1,
        "TransactionTypeId": 2,
        "Province": "NB",
        "CurrentPage": 1,
        "RecordsPerPage": 50
    }

    try:
        res = requests.post(URL, json=payload)
        data = res.json()

        listings = []

        for item in data.get("Results", []):
            prop = item.get("Property", {})

            price = prop.get("PriceUnformattedValue")
            address = prop.get("Address", {}).get("AddressText", "")
            desc = item.get("PublicRemarks", "")
            mls = item.get("MlsNumber", "N/A")

            if not price:
                continue

            listings.append({
                "price": int(price),
                "address": address,
                "description": desc,
                "mls": mls
            })

        return pd.DataFrame(listings)

    except Exception as e:
        print("Fetch failed:", e)
        return pd.DataFrame([
            {"price": 150000, "address": "Fallback Property 1", "mls": "TEST1"},
            {"price": 220000, "address": "Fallback Property 2", "mls": "TEST2"},
            {"price": 180000, "address": "Fallback Property 3", "mls": "TEST3"}
        ])

def analyze(df):
    results = []
    prices = df["price"].tolist()

    for _, row in df.iterrows():
        price = row["price"]

        comps = get_comps(price, prices)
        arv = calculate_arv(price, comps, row.get("description", ""))
        flip = flip_profit(price, arv)

        rent = estimate_rent(price)
        mortgage = mortgage_payment(price)
        flow = rent - mortgage

        results.append({
            "MLS": row.get("mls", "N/A"),
            "Address": row["address"],
            "Price": price,
            "ARV": round(arv),
            "Flip Profit": round(flip),
            "Cash Flow": round(flow)
        })

    return pd.DataFrame(results)

def run_streamlit():
    import streamlit as st

    st.set_page_config(page_title="NB Deal Finder", layout="wide")
    st.title("🏠 NB Deal Finder Pro")

    st.sidebar.header("🔍 Filters")
    strategy = st.sidebar.selectbox("Strategy", ["Flip", "Rental"])
    min_price, max_price = st.sidebar.slider("Price Range", 50000, 1000000, (100000, 400000))
    min_profit = st.sidebar.slider("Min Flip Profit", 0, 200000, 20000)
    min_cashflow = st.sidebar.slider("Min Cash Flow", -1000, 2000, 0)
    max_results = st.sidebar.slider("Results", 1, 50, 10)

    df = fetch_listings()
    results = analyze(df)

    results = results[(results["Price"] >= min_price) & (results["Price"] <= max_price)]

    if strategy == "Flip":
        results = results[results["Flip Profit"] >= min_profit]
        results = results.sort_values(by="Flip Profit", ascending=False)
    else:
        results = results[results["Cash Flow"] >= min_cashflow]
        results = results.sort_values(by="Cash Flow", ascending=False)

    col1, col2, col3 = st.columns(3)
    col1.metric("Deals Found", len(results))
    col2.metric("Best Flip", f"${results['Flip Profit'].max() if not results.empty else 0}")
    col3.metric("Best Cash Flow", f"${results['Cash Flow'].max() if not results.empty else 0}")

    st.markdown("---")

    for _, row in results.head(max_results).iterrows():
        with st.container():
            col1, col2 = st.columns([3,1])

            with col1:
                st.subheader(row['Address'])
                st.write(f"MLS: {row['MLS']}")
                st.write(f"💰 Price: ${row['Price']}")
                st.write(f"🏗️ ARV: ${row['ARV']}")
                st.write(f"🔥 Flip Profit: ${row['Flip Profit']}")
                st.write(f"💵 Cash Flow: ${row['Cash Flow']}")

            with col2:
                st.success("Good Deal" if row['Flip Profit'] > 20000 else "Average")

            st.markdown("---")

def main():
    try:
        import streamlit
        run_streamlit()
    except ImportError:
        print("Install streamlit to run the app UI.")

if __name__ == "__main__":
    main()
