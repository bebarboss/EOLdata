import pandas as pd
import oracledb
import datetime

oracledb.init_oracle_client(lib_dir=r"C:\Users\41476492\Oracle\instantclient_21_14")

def connect_oracle(sql):
    dsn = "(DESCRIPTION=(ADDRESS=(PROTOCOL=TCP)(HOST=10.151.26.3)(PORT=1521))(CONNECT_DATA=(SID=ACTL)))"
    with oracledb.connect(user='actlusr', password='actlusr', dsn=dsn) as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchall()
            col_names = [desc[0] for desc in cur.description]
            return pd.DataFrame(rows, columns=col_names)

# ---------------- Helper ----------------

def package_group(value):
    pkg = {
        "HE1": ["SOICW06"],
        "SOT 3/4 L": ["SOT2-03", "SOT1-04", "SOT 3/4 L"],
        "SOT 5/6/8 L": ["SOT 5/6/8 L", "SOT2305", "SOT2306", "SOT2308"],
        "MSOP": ["8/10L MSOP", "MSOP-08", "MSOP-10"],
        "MSOP": ["12/16L MSOP", "MSOP-12", "MSOP-16"],
        "TSSOP": ["8L TSSOP", "TSSOP08"],
        "TSSOP": ["14/16L TSSOP", "TSSOP14", "TSSOP16"],
        "TSSOP": ["20/24L TSSOP", "TSSOP20", "TSSOP24"],
        "TSSOP": ["28/31/38L TSSOP", "TSSOP28", "TSSOP31", "TSSOP38"],
        "48L SSOP": ["48L SSOP", "SSOP-48"],
        "DFN": ["DFN", "CUCLIP"]
    }
    for group, values in pkg.items():
        if value in values or value == group:
            return group
    return value

def resolve_pkg(code, group):
    mapped = package_group(code)
    return group if mapped == code else mapped

def flow_type(value):
    return "ASSY TEST" if "T" in value else "ASSY ONLY"

def clean_df(df):
    return (
        df
        .replace({None: "", "None": ""})   # <<< สำคัญ
        .where(pd.notna(df), "")
    )


# ---------------- Main ----------------

def preprocessing():

    sql = """WITH RankedLots AS (
        SELECT WL.CUST_CODE,
               WL.ORDER_NO || '.' || WL.ORDER_SUB_LOT AS LOT,
               WL.ORDER_NO,
               WL.ORDER_SUB_LOT,
               WL.PACKAGE_CODE,
               WL.LEADS,
               WL.PACKAGE_GROUP,
               WL.LEADS || 'L' || WL.PACKAGE_GROUP AS PKG,
               WL.LOT_STATE,
               HL.REASON_CODE,
               WL.CUST_ASSY_LOT,
               WL.ORDER_TYPE,
               WL.ON_WIP_OPTN_CODE,
               WL.ON_AREA_CODE,
               WL.LOT_FLOW_TYPE,
               CEIL(WL.CURRENT_QTY / 1000) AS CURRENT_QTY,
               ROW_NUMBER() OVER (
                   PARTITION BY WL.ORDER_NO, WL.ORDER_SUB_LOT 
                   ORDER BY WL.START_DATE DESC
               ) AS RN
        FROM BWIPDBA.WIP_LOT_W WL
        LEFT JOIN BWIPDBA.WIP_HOLD_LOT HL
            ON WL.ORDER_NO = HL.ORDER_NO
            AND WL.ORDER_SUB_LOT = HL.ORDER_SUB_LOT
        WHERE WL.ON_ENTITY_CODE = 130
          AND WL.ORDER_TYPE != 'E'
          AND WL.ON_AREA_CODE = 'PEOL'
    )
    SELECT *
    FROM RankedLots
    WHERE RN = 1
    """

    data = connect_oracle(sql)

    data["LOT_FLOW_TYPE"] = data["LOT_FLOW_TYPE"].apply(flow_type)
    dfcode = data["PACKAGE_CODE"].str.slice(0, 7)
    data["PKG"] = [
        resolve_pkg(code, group)
        for code, group in zip(dfcode, data["PACKAGE_GROUP"])
    ]
    return data

    # ---------- Pivot ----------
def generate_report():
    data = preprocessing()
    pivot = pd.pivot_table(
        data,
        index=["LOT_FLOW_TYPE", "PKG"],
        columns="ON_WIP_OPTN_CODE",
        values="CURRENT_QTY",
        aggfunc="sum"
    )

    # ---------- Combine ----------
    if {"X-RAY", "PKG CURE"}.issubset(pivot.columns):
        pivot["PMC"] = (
            pivot[["X-RAY", "PKG CURE"]]
            .apply(pd.to_numeric, errors="coerce")
            .sum(axis=1)
        )
        pivot.drop(columns=["X-RAY", "PKG CURE"], inplace=True)

    if {"PLATE MATTIN", "ABAKE"}.issubset(pivot.columns):
        pivot["PLATE"] = (
            pivot[["PLATE MATTIN", "ABAKE"]]
            .apply(pd.to_numeric, errors="coerce")
            .sum(axis=1)
        )
        pivot.drop(columns=["PLATE MATTIN", "ABAKE"], inplace=True)

    # ---------- Column Order ----------
    header = [
        "SEAL", "PMC", "REFLOW", "FRAME CLEANING",
        "DEFLASH", "TEMP CYCLE", "LASER DEFLASH",
        "LASER MARK BACK", "LASER MARK TOP",
        "DEJUNK", "PLATE",
        "TNF", "AFOI 100%", "APACK"
    ]
    pivot = pivot.reindex(columns=header)

    # ---------- Index Order ----------
    index_order = [
        "SOT 3/4 L", "SOT 5/6/8 L", "TSOT", "SC70",
        "MSOP", "TSSOP",
        "QFP", "QSOP", "SOIC", "48L SSOP",
        "TSOC", "HE1", "CUCLIP"
    ]

    lot_flow_types = pivot.index.get_level_values(0).unique()
    new_index = pd.MultiIndex.from_product(
        [lot_flow_types, index_order],
        names=["LOT_FLOW_TYPE", "PKG"]
    )

    pivot = pivot.reindex(new_index)

    # ---------- Split ----------
    assy_only = pivot.xs("ASSY ONLY", level=0, drop_level=False).reset_index()
    assy_test = pivot.xs("ASSY TEST", level=0, drop_level=False).reset_index()

    assy_only.drop(columns=["LOT_FLOW_TYPE"], inplace=True)
    assy_test.drop(columns=["LOT_FLOW_TYPE"], inplace=True)

    # ---------- Drop Columns ----------
    assy_only.drop(columns=["DEFLASH", "REFLOW"], errors="ignore", inplace=True)
    assy_test.drop(columns=["LASER DEFLASH", "LASER MARK BACK", "TEMP CYCLE"], errors="ignore", inplace=True)

    # ---------- FINAL CLEAN ----------
    assy_only = clean_df(assy_only)
    assy_test = clean_df(assy_test)

    return assy_only, assy_test
