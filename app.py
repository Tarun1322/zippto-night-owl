import json, pandas as pd, plotly.express as px, plotly.graph_objects as go, streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")
load = st.cache_data(lambda n: pd.read_csv(f"data/cleaned/{n}.csv"))
o = st.cache_data(lambda: pd.read_parquet("data/cleaned/orders_clean.parquet"))()
res = json.load(open("data/cleaned/results.json"))
o["band"] = o.is_night.map({True: "Night", False: "Day"})

st.title("Zippto Night Owl: is late night paying for itself?")
sb = st.sidebar
city = sb.multiselect("City", sorted(o.city.unique()))
band = sb.multiselect("Hour band", ["Night", "Day"])
weeks = sb.slider("Week (launch = 9)", 1, 16, (9, 16))
grp = sb.multiselect("Experiment group", ["free_delivery", "control"])
f = o[o.week.between(*weeks)]
for col, sel in [("city", city), ("band", band), ("grp", grp)]:
    if sel:
        f = f[f[col].isin(sel)]
t1, t2, t3, t4 = st.tabs(["Overview & economics", "Experiment", "Data quality", "12 questions"])

with t1:
    if f.empty:
        st.info("No orders match these filters.")
    else:
        timed = f.dropna(subset=["delivered_minutes"])
        night = f[f.is_night & f.post].groupby("customer_id").size()
        cards = {"Orders": f"{len(f):,}", "GMV (₹ lakh)": f"{f.gmv.sum()/1e5:,.1f}", "AOV": f"₹{f.gmv.mean():,.0f}",
                 "Margin/order": f"₹{(f.var_cm - f.store_cost).mean():,.1f}",
                 "Night repeat": f"{(night >= 2).mean():.1%}" if len(night) else "n/a",
                 "On-time": f"{(timed.delivered_minutes <= timed.promised_minutes).mean():.1%}" if len(timed) else "n/a"}
        for c, (k, v) in zip(st.columns(6), cards.items()):
            c.metric(k, v)
        st.caption("Night store cost is spread over each store-week's night orders. Margin is before refunds, per the cost sheet.")
        for b, g in f.groupby("band"):
            m = g[["gmv", "discount", "net_rev", "rider_cost", "packaging", "store_cost"]].mean()
            cm = m.net_rev - m.rider_cost - m.packaging - m.store_cost
            fig = go.Figure(go.Waterfall(
                x=["GMV", "Discount", "Supplier share (78%)", "Delivery fee", "Rider", "Packaging", "Night store", "Margin"],
                measure=["absolute"] + ["relative"] * 6 + ["total"],
                y=[m.gmv, -m.discount, -0.78*(m.gmv-m.discount), g.delivery_fee.mean(), -m.rider_cost, -m.packaging, -m.store_cost, cm]))
            fig.update_layout(title=f"{b}: ₹ per order, margin ₹{cm:,.1f}", height=360)
            st.plotly_chart(fig)
        by = f.assign(cm=f.var_cm - f.store_cost).groupby(["city", "band"], as_index=False).cm.mean()
        st.plotly_chart(px.bar(by, x="city", y="cm", color="band", barmode="group", title="Margin per order by city (₹)"))

with t2:
    st.caption("Full 8-week experiment on all assigned users. Sidebar filters don't apply here, so the randomisation stays intact.")
    fa = res["facts"]
    st.write(f"Split check p = {fa['srm_p']:.2f}. City balance p = {fa['city_balance_p']:.2f}.")
    st.dataframe(load("experiment").round(4), hide_index=True)
    w = load("weekly")
    fig = go.Figure(go.Scatter(x=w.metric, y=w.lift_pct, mode="lines+markers",
          error_y=dict(array=100*(w.hi-w["diff"])/w.control)))
    fig.update_layout(title="Night-order lift by week since launch (%, 95% CI)")
    st.plotly_chart(fig)
    fc = load("forecast")
    fig = px.line(fc, x="week", y=["forecast", "lo", "hi"], title="Night orders, next 4 weeks (trend, 95% band)")
    st.plotly_chart(fig)

with t3:
    st.dataframe(pd.DataFrame(res["facts"]["funnel"], columns=["Step", "Rows removed", "Rows left"]), hide_index=True)
    st.write(f"City labels standardised on {res['facts']['city_variants_fixed']:,} raw rows. "
             f"{res['answers']['Q11']['rows'][0]['utc_rows']:,} raw rows converted from UTC to IST.")

with t4:
    for k, a in res["answers"].items():
        st.subheader(f"{k}. {a['title']}")
        st.dataframe(pd.DataFrame(a["rows"]), hide_index=True)
        with st.expander("SQL"):
            st.code(a["sql"], language="sql")
