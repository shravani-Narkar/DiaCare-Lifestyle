import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="DiaCare Lifestyle",
    page_icon="💜",
    layout="wide"
)
# -----------------------------------
# CENTRAL DIACARE DESIGN
# -----------------------------------
st.markdown("""
<style>
.stApp {
    background: linear-gradient(
        135deg, #FAF7FF, #F4F0FC, #F0F8F5
    );
    color: #40364D;
}

.block-container {
    max-width: 1150px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

h1, h2, h3 {
    color: #7556A5 !important;
}

.stButton > button {
    background: #A58ACB;
    color: white;
    border-radius: 25px;
    border: none;
    padding: 0.6rem 1.4rem;
}

.stButton > button:hover {
    background: #8668B2;
    color: white;
}

div[data-testid="stMetric"] {
    background: #EEE7FA;
    padding: 18px;
    border-radius: 18px;
    border: 1px solid #DED2F0;
}

div[data-testid="stAlert"] {
    border-radius: 15px;
}

/* Homepage hero */
.hero-card {
    background: linear-gradient(120deg, #EDE4FA, #E5F3ED);
    padding: 35px;
    border-radius: 24px;
    border: 1px solid #E1D7EF;
    position: relative;
    overflow: hidden;
}

.hero-card h1 {
    color: #7556A5;
    font-size: 2.5rem;
    margin-bottom: 8px;
}

.hero-card p {
    color: #51465F;
    font-size: 1.05rem;
}

.hero-watermark {
    font-size: 85px;
    opacity: 0.16;
    position: absolute;
    right: 35px;
    top: 20px;
}

.feature-card {
    background: rgba(255,255,255,0.72);
    border: 1px solid #E5DDF0;
    border-radius: 18px;
    padding: 22px;
    min-height: 150px;
}

.feature-icon {
    font-size: 32px;
}

.feature-card h3 {
    margin-top: 8px;
    font-size: 19px;
}

.feature-card p {
    color: #665B70;
    font-size: 14px;
}
</style>
""", unsafe_allow_html=True)
# -----------------------------------
# SIDEBAR NAVIGATION
# -----------------------------------
st.sidebar.title("💜 DiaCare")
st.sidebar.caption("Your everyday health companion")

page = st.sidebar.radio(
    "Explore",
    [
        "Home",
        "DiaRetina",
        "Smart Nutrition",
        "Routine Manager",
        "Lifestyle Companion",
    ],
    key="main_navigation"
)

st.sidebar.divider()
st.sidebar.caption("Small habits. Healthier living. 💜")
# -----------------------------------
# HOMEPAGE
# -----------------------------------
if page == "Home":
    from Health_Dashboard.app import render
    render()
# -----------------------------------
# DIARETINA
# -----------------------------------

elif page == "DiaRetina":

    from DiaRetina.app import render
    render()
# -----------------------------------
# SMART NUTRITION
# -----------------------------------
elif page == "Smart Nutrition":

    from Smart_Nutrition.app import render
    render()
# -----------------------------------
# ROUTINE MANAGER
# -----------------------------------
elif page == "Routine Manager":
    from Routine_Manager.app import render
    render()
# -----------------------------------
# LIFESTYLE COMPANION
# -----------------------------------
elif page == "Lifestyle Companion":
    from Lifestyle_Companion.app import render
    render()