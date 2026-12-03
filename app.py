import sys, tempfile
from pathlib import Path
import streamlit as st
import folium
from streamlit_folium import st_folium

sys.path.insert(0, str(Path(__file__).parent))
from backend import routes, agent
from vision.detect import detect

st.set_page_config(page_title="MASAR Drone", page_icon="🚁", layout="wide")
st.markdown("<style>html,body,[class*='css']{direction:rtl;text-align:right}</style>", unsafe_allow_html=True)
st.title("🚁 MASAR Drone — الوكيل الذكي لمراقبة الطرق وتخطيط المسارات")

places = routes.PLACES
c1, c2 = st.columns(2)
a = c1.selectbox("من", list(places), index=0)
b = c2.selectbox("إلى", list(places), index=1)
COLORS = {"pothole": "red", "water": "blue", "construction": "orange"}
ICONS = {"pothole": "exclamation-sign", "water": "tint", "construction": "wrench"}

with st.sidebar:
    st.header("📸 لقطة المسيّرة")
    up = st.file_uploader("ارفعي صورة (تمثل لقطة المسيّرة)", type=["jpg", "jpeg", "png"])
    if up:
        st.image(up)
        tmp = Path(tempfile.gettempdir()) / up.name
        tmp.write_bytes(up.getvalue())
        found = detect(str(tmp))
        if found:
            st.success("تم الكشف: " + "، ".join(f"{agent.TYPE_AR.get(x['type'], x['type'])} ({x['confidence']})" for x in found))
        else:
            st.info("ما انكشف خطر في الصورة")

if st.button("🚚 احسبي المسارات", type="primary"):
    st.session_state.plan = routes.plan(places[a], places[b])

if "plan" in st.session_state:
    p = st.session_state.plan
    if p["source"] == "demo":
        st.caption("⚠️ وضع تجريبي (بدون اتصال OSRM)")
    st.warning(agent.build_full_message(p))
    labels = {"fastest": "الأسرع", "safest": "الأكثر أماناً", "balanced": "المتوازن"}
    choice = st.radio("اختاري المسار", list(labels), format_func=lambda k: labels[k], horizontal=True)
    r = p[choice]
    st.metric("الوقت (دقيقة)", round(r["duration_min"]))
    m = folium.Map(location=places[a], zoom_start=9)
    folium.PolyLine(r["coords"], color="green", weight=6).add_to(m)
    folium.Marker(places[a], tooltip="الشاحنة 🚚", icon=folium.Icon(color="green", icon="truck", prefix="fa")).add_to(m)
    folium.Marker(places[b], tooltip="الوجهة", icon=folium.Icon(color="black")).add_to(m)
    for h in p["active_hazards"]:
        folium.Marker((h["lat"], h["lon"]), tooltip=f"{agent.TYPE_AR[h['type']]} - خطورة {h['severity']}",
                      icon=folium.Icon(color=COLORS[h["type"]], icon=ICONS[h["type"]])).add_to(m)
    st_folium(m, width=900, height=500)
    report_text = agent.build_report(p, choice, a, b)
    st.download_button("📄 حمّلي تقرير الرحلة", data=report_text.encode("utf-8"),
                       file_name="taqrir_masar.txt", mime="text/plain")
    imp = agent.impact(p)
    st.success(f"الأثر: الأأمن يتجنب {imp['hazards_avoided']} خطر بفرق {imp['extra_minutes']} دقيقة.")
