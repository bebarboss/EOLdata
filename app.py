import streamlit as st
from main import generate_report,preprocessing

# ---------- Page config ----------
st.set_page_config(
    page_title="EOL Dashboard",
    layout="wide"
)

st.markdown("""
<style>
body {
    background-color: #f0f2f6;  /* เปลี่ยนเป็นสีที่ต้องการ */
}
/* Data editor font และสี container */
div[data-testid="stDataEditor"] {
    font-family: Consolas, monospace;
    font-size: 11px;
    background-color: #f9f9f9; /* สีพื้นหลังของ container */
    color: #1f1f1f;             /* สีตัวอักษรทั้งหมด */
    border-radius: 8px;
    padding: 4px;
}

/* ปรับความกว้าง column ตัวเลข */
div[data-testid="stDataEditor"] td:not([data-field="pkg"]) {
    white-space: nowrap;
    padding-left: 6px;
    padding-right: 6px;
}

/* column pkg wrap ตามปกติ */
div[data-testid="stDataEditor"] td[data-field="pkg"] {
    white-space: normal;
}
            div.stButton > button {
    width: 150px;       /* กำหนดความกว้าง */
    height: 40px;       /* กำหนดความสูง */
    font-size: 14px;    /* ขนาดตัวอักษร */
    font-weight: bold;
    background-color: #1f77b4;
    color: white;
    border-radius: 8px;
    margin-bottom: 5px; /* เว้นระยะระหว่างปุ่ม */
}
</style>
""", unsafe_allow_html=True)

# ---------- Sidebar ----------
st.sidebar.title("MENU")

if "menu" not in st.session_state:
    st.session_state["menu"] = "Inventory EOL"
def set_menu(menu_name):
    st.session_state["menu"] = menu_name

# ปุ่มเมนู
st.sidebar.button("Inventory EOL", on_click=set_menu, args=("Inventory EOL",))
st.sidebar.button("DataEOL", on_click=set_menu, args=("DataEOL",))
st.sidebar.button("Setting", on_click=set_menu, args=("Setting",))

menu = st.session_state.menu
# ---------- Main ----------
st.title("EOL Production Dashboard")

if menu == "Inventory EOL":

    with st.spinner("Loading data..."):
        assy_only, assy_test = generate_report()

    tab1, tab2 = st.tabs(["ASSY ONLY", "ASSY TEST"])

    with tab1:
        st.subheader("ASSY ONLY")
        edited_assy_only = st.dataframe(
            assy_only,
            use_container_width=True,
            height=500,
            hide_index=True
        )

    with tab2:
        st.subheader("ASSY TEST")
        edited_assy_test = st.dataframe(
            assy_test,
            use_container_width=True,
            height=500,
            hide_index=True,
            
        )

elif menu == "DataEOL":
    st.header("Row data lot in EOL")
    st.dataframe(preprocessing())

elif menu == "Setting":
    st.info("Setting page (coming soon)")
