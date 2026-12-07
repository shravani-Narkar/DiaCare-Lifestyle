import streamlit as st
from dotenv import load_dotenv

import ui_theme

load_dotenv()

st.set_page_config(
    page_title="DiaCare Lifestyle",
    page_icon="💜",
    layout="wide"
)

# Central design system (all styling lives in ui_theme.py)
ui_theme.inject_theme()

# -----------------------------------
# SIDEBAR NAVIGATION
# -----------------------------------
st.sidebar.title("💜 DiaCare")
st.sidebar.caption("Your everyday health companion")

pages = [
    "Home",
    "DiaRetina",
    "Smart Nutrition",
    "Routine Manager",
    "Lifestyle Companion"
]

if "selected_page" not in st.session_state:
    st.session_state.selected_page = "Home"

for item in pages:
    if st.sidebar.button(item, key=item, use_container_width=True):
        st.session_state.selected_page = item

page = st.session_state.selected_page

st.markdown("""
<style>
[data-testid="stSidebar"] button {
    border-radius: 12px;
    background: transparent;
    color: #E7DDF5;
    border: 1px solid #A991D4;
    margin-bottom: 6px;
    text-align: left;
}
[data-testid="stSidebar"] button:hover {
    background: #39245B;
    color: white;
}
</style>
""", unsafe_allow_html=True)

st.sidebar.divider()
st.sidebar.markdown("""
<p style="
    color: #C5A9E8;
    font-size: 16px;
    font-weight: 600;
    font-style: poppins;
    letter-spacing: 0.5px;
    margin-top: -5px;
">
    Small habits. Healthier living. 💜
</p>
""", unsafe_allow_html=True)

# -----------------------------------
# PAGE BACKGROUND
# -----------------------------------
ui_theme.set_page_bg("Home")

# -----------------------------------
# PAGES
# -----------------------------------
if page == "Home":
    ui_theme.hero()
    ui_theme.live_bar()
    st.write("")
    ui_theme.feature_cards()
    from Health_Dashboard.app import render
    render()

elif page == "DiaRetina":
    from DiaRetina.app import render
    render()

elif page == "Smart Nutrition":
    from Smart_Nutrition.app import render
    render()

elif page == "Routine Manager":
    from Routine_Manager.app import render
    render()

elif page == "Lifestyle Companion":
    from Lifestyle_Companion.app import render
    render()