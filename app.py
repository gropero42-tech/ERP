"""BarangayServe - Admin Analytics Dashboard (Streamlit)

Loads the bundled CSV files from ./data automatically. No upload needed.
Run:  streamlit run app.py
"""
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="BarangayServe | Admin Dashboard", page_icon="🏛️", layout="wide")

DATA = Path(__file__).parent / "data"
TEAL, GOLD, CORAL, NAVY, BLUE, SAGE = "#0F766E", "#F4B942", "#E8604C", "#0B3C49", "#2F7FA3", "#5B8E7D"
STATUS_COLORS = {"Pending": GOLD, "Approved": BLUE, "Ready for Pickup": TEAL, "Rejected": CORAL}
STATUS_ORDER = ["Pending", "Approved", "Ready for Pickup", "Rejected"]
TODAY = pd.Timestamp(date.today())


def _ver(v):
    out = []
    for p in v.split(".")[:2]:
        digits = "".join(ch for ch in p if ch.isdigit())
        out.append(int(digits) if digits else 0)
    return tuple(out)


# Newer Streamlit uses width="stretch"; older versions use use_container_width=True
STRETCH = {"width": "stretch"} if _ver(st.__version__) >= (1, 50) else {"use_container_width": True}

st.markdown(
    """
    <style>
    .block-container {padding-top: 1.5rem;}
    div[data-testid="stMetric"] {background:#fff; border:1px solid #E1ECE9; border-radius:12px; padding:14px 16px;
        box-shadow:0 2px 6px rgba(11,60,73,.08);}
    div[data-testid="stMetricLabel"] p {font-weight:600; color:#64748B;}
    h1, h2, h3 {color:#0B3C49;}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_data():
    residents = pd.read_csv(DATA / "residents.csv", parse_dates=["birthdate"])
    types = pd.read_csv(DATA / "certificate_types.csv")
    requests = pd.read_csv(DATA / "certificate_requests.csv", parse_dates=["date_requested", "date_issued"])
    users = pd.read_csv(DATA / "users.csv")

    residents["full_name"] = residents["first_name"] + " " + residents["last_name"]
    residents["age"] = ((TODAY - residents["birthdate"]).dt.days // 365).astype(int)
    residents["age_group"] = pd.cut(
        residents["age"], bins=[-1, 17, 29, 44, 59, 200],
        labels=["0-17", "18-29", "30-44", "45-59", "60+"],
    )

    staff = users.set_index("user_id")["full_name"]
    req = (
        requests.merge(residents[["resident_id", "full_name", "purok_zone", "has_blotter", "is_indigent"]], on="resident_id", how="left")
        .merge(types[["cert_type_id", "cert_name", "fee"]], on="cert_type_id", how="left")
    )
    req["processed_by_name"] = req["processed_by"].map(staff).fillna("-")
    req["month"] = req["date_requested"].dt.to_period("M").dt.to_timestamp()
    req["remarks"] = req["remarks"].fillna("")
    return residents, types, req, users


residents, types, req, users = load_data()

# ---------------- sidebar filters ----------------
with st.sidebar:
    st.markdown("## 🏛️ BarangayServe")
    st.caption("Admin Analytics Dashboard")
    min_d, max_d = req["date_requested"].min().date(), req["date_requested"].max().date()
    date_range = st.date_input("Date requested", (min_d, max_d), min_value=min_d, max_value=max_d)
    puroks = sorted(residents["purok_zone"].unique())
    sel_purok = st.multiselect("Purok / Zone", puroks, default=puroks)
    cert_names = types["cert_name"].tolist()
    sel_cert = st.multiselect("Certificate type", cert_names, default=cert_names)
    sel_status = st.multiselect("Request status", STATUS_ORDER, default=STATUS_ORDER)
    st.divider()
    st.caption("Sample data loaded from the /data folder (residents, certificate_types, certificate_requests, users).")

if isinstance(date_range, tuple) and len(date_range) == 2:
    d0, d1 = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
else:
    d0, d1 = pd.Timestamp(min_d), pd.Timestamp(max_d)

res_f = residents[residents["purok_zone"].isin(sel_purok)]
req_f = req[
    req["date_requested"].between(d0, d1 + pd.Timedelta(days=1))
    & req["purok_zone"].isin(sel_purok)
    & req["cert_name"].isin(sel_cert)
    & req["status"].isin(sel_status)
]
released = req_f[req_f["status"] == "Ready for Pickup"]
pending = req_f[req_f["status"] == "Pending"]
blotter_alerts = pending[(pending["cert_name"] == "Barangay Clearance") & (pending["has_blotter"])]

# ---------------- header + KPIs ----------------
st.title("BarangayServe Admin Dashboard")
st.caption("Web-Based Resident Profile and Certificate Request System  |  IS 112 Enterprise Resource Planning")

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Registered residents", f"{len(res_f):,}", f"{(res_f['verification_status'] == 'Verified').mean():.0%} verified" if len(res_f) else None, delta_color="off")
k2.metric("Pending requests", f"{len(pending):,}")
k3.metric("Released certificates", f"{len(released):,}")
k4.metric("Fees collected", f"₱{released['fee'].sum():,.0f}")
k5.metric("Blotter alerts", f"{len(blotter_alerts):,}", "needs review" if len(blotter_alerts) else "none", delta_color="inverse" if len(blotter_alerts) else "off")

tab_over, tab_demo, tab_req, tab_res, tab_verify = st.tabs(
    ["📊 Overview", "👥 Demographics", "📄 Requests", "🧾 Residents", "🔍 Verify Certificate"]
)

# ---------------- Overview ----------------
with tab_over:
    if req_f.empty:
        st.info("No requests match the current filters.")
    else:
        c1, c2 = st.columns([3, 2])
        monthly = req_f.groupby(["month", "status"]).size().reset_index(name="requests")
        fig = px.bar(monthly, x="month", y="requests", color="status", color_discrete_map=STATUS_COLORS,
                     category_orders={"status": STATUS_ORDER}, title="Requests per month")
        fig.update_layout(xaxis_title=None, yaxis_title=None, legend_title=None, bargap=0.25)
        fig.update_xaxes(dtick="M1", tickformat="%b %Y")
        c1.plotly_chart(fig, **STRETCH)

        st_counts = req_f["status"].value_counts().reindex(STATUS_ORDER).dropna().reset_index()
        st_counts.columns = ["status", "requests"]
        fig = px.pie(st_counts, names="status", values="requests", hole=0.55, color="status",
                     color_discrete_map=STATUS_COLORS, title="Request status")
        fig.update_traces(textinfo="label+value")
        fig.update_layout(showlegend=False)
        c2.plotly_chart(fig, **STRETCH)

        c3, c4 = st.columns(2)
        by_cert = req_f.groupby("cert_name").size().reset_index(name="requests").sort_values("requests")
        fig = px.bar(by_cert, x="requests", y="cert_name", orientation="h", title="Requests by certificate type",
                     color_discrete_sequence=[TEAL], text="requests")
        fig.update_layout(xaxis_title=None, yaxis_title=None)
        c3.plotly_chart(fig, **STRETCH)

        fees = released.groupby("month")["fee"].sum().reset_index()
        fig = px.line(fees, x="month", y="fee", markers=True, title="Fees collected per month (₱)",
                      color_discrete_sequence=[GOLD])
        fig.update_layout(xaxis_title=None, yaxis_title=None)
        fig.update_xaxes(dtick="M1", tickformat="%b %Y")
        c4.plotly_chart(fig, **STRETCH)

        c5, c6 = st.columns(2)
        by_purok = req_f.groupby("purok_zone").size().reset_index(name="requests")
        fig = px.bar(by_purok, x="purok_zone", y="requests", title="Requests by purok / zone",
                     color_discrete_sequence=[BLUE], text="requests")
        fig.update_layout(xaxis_title=None, yaxis_title=None)
        c5.plotly_chart(fig, **STRETCH)

        done = req_f[req_f["status"] == "Ready for Pickup"].copy()
        done["days_to_issue"] = (done["date_issued"] - done["date_requested"]).dt.days
        if not done.empty:
            avg = done.groupby("cert_name")["days_to_issue"].mean().round(1).reset_index()
            fig = px.bar(avg, x="cert_name", y="days_to_issue", title="Average processing time (days)",
                         color_discrete_sequence=[SAGE], text="days_to_issue")
            fig.update_layout(xaxis_title=None, yaxis_title=None)
            c6.plotly_chart(fig, **STRETCH)

# ---------------- Demographics ----------------
with tab_demo:
    if res_f.empty:
        st.info("No residents match the current filters.")
    else:
        d1c, d2c, d3c = st.columns(3)
        d1c.metric("Senior citizens (60+)", f"{int(res_f['is_senior'].sum())}")
        d2c.metric("PWD", f"{int(res_f['is_pwd'].sum())}")
        d3c.metric("Indigent", f"{int(res_f['is_indigent'].sum())}")

        a, b = st.columns(2)
        ag = res_f["age_group"].value_counts().sort_index().reset_index()
        ag.columns = ["age_group", "residents"]
        fig = px.bar(ag, x="age_group", y="residents", title="Residents by age group", color_discrete_sequence=[TEAL], text="residents")
        fig.update_layout(xaxis_title=None, yaxis_title=None)
        a.plotly_chart(fig, **STRETCH)

        gd = res_f["gender"].value_counts().reset_index()
        gd.columns = ["gender", "residents"]
        fig = px.pie(gd, names="gender", values="residents", hole=0.5, title="Gender",
                     color_discrete_sequence=[BLUE, CORAL])
        b.plotly_chart(fig, **STRETCH)

        c, d = st.columns(2)
        pk = res_f["purok_zone"].value_counts().sort_index().reset_index()
        pk.columns = ["purok_zone", "residents"]
        fig = px.bar(pk, x="purok_zone", y="residents", title="Residents per purok / zone", color_discrete_sequence=[NAVY], text="residents")
        fig.update_layout(xaxis_title=None, yaxis_title=None)
        c.plotly_chart(fig, **STRETCH)

        cs = res_f["civil_status"].value_counts().reset_index()
        cs.columns = ["civil_status", "residents"]
        fig = px.pie(cs, names="civil_status", values="residents", hole=0.5, title="Civil status",
                     color_discrete_sequence=[TEAL, GOLD, CORAL, SAGE])
        d.plotly_chart(fig, **STRETCH)

        e, f = st.columns(2)
        vs = res_f["voter_status"].value_counts().reset_index()
        vs.columns = ["voter_status", "residents"]
        fig = px.bar(vs, x="voter_status", y="residents", title="Voter status", color_discrete_sequence=[BLUE], text="residents")
        fig.update_layout(xaxis_title=None, yaxis_title=None)
        e.plotly_chart(fig, **STRETCH)

        vf = res_f["verification_status"].value_counts().reset_index()
        vf.columns = ["verification_status", "residents"]
        fig = px.pie(vf, names="verification_status", values="residents", hole=0.5, title="Profile verification",
                     color_discrete_sequence=[TEAL, GOLD])
        f.plotly_chart(fig, **STRETCH)

# ---------------- Requests ----------------
with tab_req:
    if len(blotter_alerts):
        st.warning(f"⚠️ **Blotter flag:** {len(blotter_alerts)} pending Barangay Clearance request(s) are from residents with a blotter record. Review before approving.")
        st.dataframe(blotter_alerts[["tracking_code", "full_name", "purok_zone", "purpose", "date_requested"]],
                     hide_index=True, **STRETCH)
    q = st.text_input("Search by tracking code, resident name, or purpose", placeholder="e.g. BRGY-2026-0100 or Santos")
    view = req_f
    if q:
        m = (view["tracking_code"].str.contains(q, case=False, na=False)
             | view["full_name"].str.contains(q, case=False, na=False)
             | view["purpose"].str.contains(q, case=False, na=False))
        view = view[m]
    show = view[["tracking_code", "full_name", "purok_zone", "cert_name", "purpose", "status", "fee", "date_requested", "date_issued", "processed_by_name", "remarks"]] \
        .sort_values("date_requested", ascending=False)
    st.caption(f"{len(show):,} request(s)")
    st.dataframe(
        show, hide_index=True, **STRETCH, height=460,
        column_config={
            "tracking_code": "Tracking code", "full_name": "Resident", "purok_zone": "Purok", "cert_name": "Certificate",
            "purpose": "Purpose", "status": "Status", "fee": st.column_config.NumberColumn("Fee (₱)", format="₱%.2f"),
            "date_requested": st.column_config.DateColumn("Requested"), "date_issued": st.column_config.DateColumn("Issued"),
            "processed_by_name": "Processed by", "remarks": "Remarks",
        },
    )
    st.download_button("⬇️ Download filtered requests (CSV)", show.to_csv(index=False).encode("utf-8"),
                       "filtered_requests.csv", "text/csv")
    st.info("Fee rule: Certificate of Indigency is automatically ₱0.00. Other fees are sample amounts in certificate_types.csv.")

# ---------------- Residents ----------------
with tab_res:
    q2 = st.text_input("Search resident by name or purok", placeholder="e.g. Maria or Purok 3", key="resq")
    rv = res_f
    if q2:
        rv = rv[rv["full_name"].str.contains(q2, case=False, na=False) | rv["purok_zone"].str.contains(q2, case=False, na=False)]
    c1, c2, c3 = st.columns(3)
    only_pending = c1.checkbox("Pending verification only")
    only_blotter = c2.checkbox("With blotter flag only")
    only_indigent = c3.checkbox("Indigent only")
    if only_pending:
        rv = rv[rv["verification_status"] == "Pending"]
    if only_blotter:
        rv = rv[rv["has_blotter"]]
    if only_indigent:
        rv = rv[rv["is_indigent"]]
    st.caption(f"{len(rv):,} resident(s)")
    st.dataframe(
        rv[["resident_id", "full_name", "age", "gender", "civil_status", "purok_zone", "contact_no", "voter_status", "is_senior", "is_pwd", "is_indigent", "has_blotter", "verification_status"]],
        hide_index=True, **STRETCH, height=480,
    )

# ---------------- Verify ----------------
with tab_verify:
    st.subheader("Certificate authenticity check")
    st.caption("Simulates the QR code page (verify?code=BRGY-2026-0001). Enter the tracking code printed on a certificate.")
    default_code = released["tracking_code"].iloc[0] if len(released) else "BRGY-2026-0001"
    code = st.text_input("Tracking code", value=default_code).strip().upper()
    hit = req[req["tracking_code"] == code]
    if code and hit.empty:
        st.error("❌ No certificate found with that code.")
    elif not hit.empty:
        r = hit.iloc[0]
        if r["status"] == "Ready for Pickup":
            st.success("✅ Authentic certificate issued by the barangay.")
        else:
            st.warning(f"This request exists but its status is **{r['status']}** (no certificate issued).")
        v1, v2 = st.columns(2)
        v1.write(f"**Resident:** {r['full_name']}")
        v1.write(f"**Purok:** {r['purok_zone']}")
        v1.write(f"**Certificate:** {r['cert_name']}")
        v1.write(f"**Purpose:** {r['purpose']}")
        v2.write(f"**Status:** {r['status']}")
        v2.write(f"**Fee:** ₱{r['fee']:,.2f}")
        v2.write(f"**Date requested:** {r['date_requested']:%b %d, %Y}")
        v2.write(f"**Date issued:** {r['date_issued']:%b %d, %Y}" if pd.notna(r["date_issued"]) else "**Date issued:** -")
        v2.write(f"**Processed by:** {r['processed_by_name']}")
