import sqlite3
from datetime import datetime, timezone
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from src.data.seed import seed_database
from src.analytics.kpi import kpis
from src.auth import authenticate, can_access, seed_demo_users
from src.persistence import log_audit, create_chat_session, add_chat_message, list_chat_history

seed_database()
seed_demo_users()

st.set_page_config(page_title="MacroOps AI", page_icon="M", layout="wide")
st.sidebar.title("MacroOps AI")
if "user" not in st.session_state:
    st.session_state.user = None

if st.session_state.user is None:
    st.title("Sign in")
    st.caption("Demo credentials use usernames below and password `macroops-demo`.")
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")
    if st.button("Sign in"):
        user = authenticate(username, password)
        if user:
            st.session_state.user = user
            log_audit(username, "login", "User authenticated")
            st.rerun()
        else:
            st.error("Invalid username or password")
    st.info("Demo users: manager, fulfillment, delivery, regional, associate")
    st.stop()

role = st.session_state.user["role"]
st.sidebar.write(f"{st.session_state.user['name']} ({role})")
if st.sidebar.button("Sign out"):
    st.session_state.user = None
    st.rerun()

all_pages = ["Dashboard", "Analytics", "Orders & SLA", "Exceptions", "Knowledge Assistant", "AI Copilot", "Model Insights", "Settings"]
available_pages = [item for item in all_pages if can_access(role, item)]
page = st.sidebar.radio("Navigation", available_pages)
st.caption("Demonstration environment - all operational records are synthetic.")

def connect():
    return sqlite3.connect("data/macroops.db")

if page == "Dashboard":
    st.title("Operations Dashboard")
    orders = pd.read_sql_query("SELECT * FROM orders", connect())
    if not orders.empty:
        orders["order_datetime"] = pd.to_datetime(orders["order_datetime"])
        start, end = st.columns(2)
        with start:
            start_date = st.date_input("Start date", orders["order_datetime"].min().date())
        with end:
            end_date = st.date_input("End date", orders["order_datetime"].max().date())
        mask = (orders["order_datetime"].dt.date >= start_date) & (orders["order_datetime"].dt.date <= end_date)
        filtered = orders.loc[mask]
        metrics = kpis(filtered)
        cards = st.columns(4)
        cards[0].metric("Total Orders", metrics["total_orders"])
        cards[1].metric("Completed", metrics["completed_orders"])
        cards[2].metric("Delayed", metrics["delayed_orders"])
        cards[3].metric("SLA Breach Rate", f"{metrics['sla_breach_rate']:.1f}%")
        cards = st.columns(4)
        cards[0].metric("On-Time Delivery", f"{metrics['on_time_delivery_rate']:.1f}%")
        cards[1].metric("Inventory Accuracy", f"{metrics['inventory_accuracy']:.1f}%")
        cards[2].metric("Picking Productivity", f"{metrics['picking_productivity']:.1f} orders/hr")
        cards[3].metric("Active Exceptions", metrics["active_exceptions"])

        trend = filtered.assign(date=filtered["order_datetime"].dt.date).groupby("date").size().rename("orders")
        st.subheader("Order volume")
        st.line_chart(trend)

        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Delivery performance")
            perf = filtered["sla_status"].value_counts()
            st.bar_chart(perf)
        with c2:
            st.subheader("Status distribution")
            st.bar_chart(filtered["order_status"].value_counts())
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Inventory status")
            inventory = pd.read_sql_query("SELECT stock_on_hand, stock_reserved FROM inventory", connect())
            if not inventory.empty:
                inventory_status = pd.Series({
                    "Available": int((inventory["stock_on_hand"] - inventory["stock_reserved"]).clip(lower=0).sum()),
                    "Reserved": int(inventory["stock_reserved"].sum()),
                    "Stockout": int((inventory["stock_on_hand"] <= 0).sum()),
                })
                st.bar_chart(inventory_status)
        with c2:
            st.subheader("Exception distribution")
            exceptions = pd.read_sql_query("SELECT exception_type, severity, status FROM exceptions", connect())
            if not exceptions.empty:
                st.bar_chart(exceptions["exception_type"].value_counts())
        st.subheader("SLA monitoring")
        sla = filtered["sla_status"].value_counts()
        st.bar_chart(sla)
    else:
        st.info("No operational records are available.")

elif page == "Analytics":
    st.title("Operations Analytics")
    from src.data.quality import quality_report
    report = quality_report()

    c1, c2, c3 = st.columns(3)
    c1.metric("Order rows", report["orders"]["row_count"])
    c2.metric("Duplicate order IDs", report["orders"]["duplicate_order_ids"])
    c3.metric("Inventory rows", report["inventory_rows"])

    tab1, tab2, tab3 = st.tabs(["Picking", "Inventory", "Stores"])
    with tab1:
        picking = pd.read_sql_query(
            "SELECT started_at, completed_at, items_picked FROM picking WHERE completed_at IS NOT NULL",
            connect(),
        )
        if not picking.empty:
            picking["started_at"] = pd.to_datetime(picking["started_at"])
            picking["completed_at"] = pd.to_datetime(picking["completed_at"])
            picking["duration_minutes"] = (picking["completed_at"] - picking["started_at"]).dt.total_seconds() / 60
            st.subheader("Picking duration distribution")
            st.bar_chart(picking.set_index("started_at")["duration_minutes"].resample("H").mean())
            st.subheader("Items picked by record")
            st.bar_chart(picking["items_picked"])
        else:
            st.info("No picking records are available.")
    with tab2:
        inventory = pd.read_sql_query(
            "SELECT store_id, stock_on_hand, stock_reserved FROM inventory",
            connect(),
        )
        if not inventory.empty:
            inventory["net_available"] = inventory["stock_on_hand"] - inventory["stock_reserved"]
            st.subheader("Net available inventory by store")
            st.bar_chart(inventory.groupby("store_id")["net_available"].sum())
            st.subheader("Stockout rows")
            st.write(int((inventory["stock_on_hand"] <= 0).sum()))
        else:
            st.info("No inventory records are available.")
    with tab3:
        stores = pd.read_sql_query(
            """SELECT o.store_id, COUNT(e.exception_id) AS exception_count
               FROM orders o LEFT JOIN exceptions e ON e.order_id=o.order_id
               GROUP BY o.store_id ORDER BY exception_count DESC""",
            connect(),
        )
        st.subheader("Exceptions by store")
        st.bar_chart(stores.set_index("store_id")["exception_count"])

elif page == "Orders & SLA":
    st.title("Orders & SLA Monitoring")
    conn = connect()
    search = st.text_input("Search order ID")
    status = st.selectbox("Status", ["All", "Pending", "Preparing", "Out for Delivery", "Delivered", "Cancelled"])
    query = "SELECT * FROM orders"
    params = []
    clauses = []
    if search:
        clauses.append("order_id LIKE ?")
        params.append(f"%{search}%")
    if status != "All":
        clauses.append("order_status = ?")
        params.append(status)
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    rows = pd.read_sql_query(query, conn, params=params)
    conn.close()
    if not rows.empty:
        def highlight(row):
            if row["sla_status"] == "Breached":
                return ["background-color: #F8D7DA"] * len(row)
            if row["sla_status"] == "At Risk":
                return ["background-color: #FFF3CD"] * len(row)
            return [""] * len(row)
        st.dataframe(rows.style.apply(highlight, axis=1), use_container_width=True)
        selected = st.selectbox("Order details", rows["order_id"].tolist())
        detail = pd.read_sql_query("SELECT * FROM orders WHERE order_id=?", connect(), params=[selected])
        st.json(detail.iloc[0].to_dict())
        prediction = pd.read_sql_query(
            "SELECT probability, risk_level, model_version, created_at FROM prediction_results WHERE order_id=? ORDER BY prediction_id DESC LIMIT 1",
            connect(),
            params=[selected],
        )
        if not prediction.empty:
            risk = prediction.iloc[0]
            st.metric("Synthetic SLA Risk", risk["risk_level"], f"{risk['probability']:.1%}")
            st.caption(f"{risk['model_version']} | Not validated on real operational data")
        st.subheader("Order journey")
        st.write("Created -> Picking -> Rider assignment -> Out for delivery -> Delivered")
    else:
        st.info("No matching orders.")

elif page == "Exceptions":
    st.title("Exception Management")
    conn = connect()
    exceptions = pd.read_sql_query("SELECT * FROM exceptions ORDER BY detected_time DESC", conn)
    conn.close()
    search_exception = st.text_input("Search exception or order ID")
    type_filter = st.multiselect(
        "Exception type",
        sorted(exceptions["exception_type"].dropna().unique().tolist()) if not exceptions.empty else [],
        default=[],
    )
    status_filter = st.multiselect(
        "Status",
        ["Open", "Investigating", "Resolved"],
        default=["Open", "Investigating", "Resolved"],
    )
    severity = st.multiselect("Severity", ["Low", "Medium", "High", "Critical"], default=["Low", "Medium", "High", "Critical"])
    shown = exceptions[exceptions["severity"].isin(severity)] if not exceptions.empty else exceptions
    if search_exception:
        search_value = search_exception.lower()
        shown = shown[
            shown["exception_id"].astype(str).str.lower().str.contains(search_value, na=False)
            | shown["order_id"].astype(str).str.lower().str.contains(search_value, na=False)
        ]
    if type_filter:
        shown = shown[shown["exception_type"].isin(type_filter)]
    shown = shown[shown["status"].isin(status_filter)]
    if not shown.empty:
        st.dataframe(shown, use_container_width=True)
        selected_id = st.selectbox("Exception", shown["exception_id"].tolist())
        row = shown[shown["exception_id"] == selected_id].iloc[0]
        assigned = st.text_input("Assigned person", value=row["assigned_person"] or "")
        new_status = st.selectbox("Status", ["Open", "Investigating", "Resolved"], index=["Open", "Investigating", "Resolved"].index(row["status"]))
        current_root_cause = row.get("root_cause") if "root_cause" in row else None
        root_cause = st.text_area("Supported root cause", value=current_root_cause or "")
        notes = st.text_area("Resolution notes", value=row["resolution_notes"] or "")
        if st.button("Save human-reviewed update"):
            conn = connect()
            conn.execute(
                "UPDATE exceptions SET assigned_person=?, status=?, resolution_notes=?, root_cause=?, resolved_time=? WHERE exception_id=?",
                (assigned, new_status, notes if new_status == "Resolved" else None, root_cause,
                 datetime.now(timezone.utc).isoformat(timespec="seconds") if new_status == "Resolved" else None, selected_id),
            )
            conn.execute(
                "INSERT INTO exception_history(exception_id, action, details, actor, created_at) VALUES (?, ?, ?, ?, ?)",
                (selected_id, "updated", f"Status={new_status}; assigned={assigned}; root_cause={root_cause}",
                 st.session_state.user["name"], datetime.now(timezone.utc).isoformat(timespec="seconds")),
            )
            conn.commit()
            conn.close()
            log_audit(st.session_state.user["name"], "exception_update",
                      f"{selected_id}: status={new_status}; assigned={assigned}")
            st.success("Exception updated")
            st.rerun()
        with st.expander("Exception history"):
            history_rows = pd.read_sql_query(
                "SELECT action, details, actor, created_at FROM exception_history WHERE exception_id=? ORDER BY created_at DESC",
                connect(),
                params=[selected_id],
            )
            if history_rows.empty:
                st.info("No recorded updates for this exception.")
            else:
                st.dataframe(history_rows, use_container_width=True)
    else:
        st.info("No exceptions.")

elif page == "Knowledge Assistant":
    st.title("RAG Knowledge Assistant")
    from src.rag.retrieval import ingest_text, retrieve
    from src.rag.provider import generate_answer
    with st.expander("Upload text or PDF"):
        uploaded = st.file_uploader("Approved knowledge document", type=["txt", "pdf"])
        title = st.text_input("Document title")
        if uploaded and st.button("Ingest document"):
            ingest_text(title or uploaded.name, uploaded.read(), uploaded.type)
            st.success("Document ingested")
    question = st.text_input("Ask an operational question")
    if question:
        chunks = retrieve(question)
        if chunks:
            st.subheader("Grounded answer")
            generated = generate_answer(question, chunks)
            st.write(generated["answer"] or "The knowledge base does not contain enough relevant information.")
            st.caption(generated["note"])
            st.subheader("Sources")
            for chunk in chunks:
                st.write(
                    f"- {chunk['title']} | {chunk['section']} "
                    f"| Chunk {chunk.get('chunk_index', 0) + 1}"
                )
        else:
            st.warning("The knowledge base does not contain enough relevant information to answer.")

elif page == "AI Copilot":
    st.title("AI Operations Copilot")
    from src.copilot.service import answer
    from src.rag.provider import generate_copilot_answer
    question = st.text_input("Operational question")
    if question:
        session_id = create_chat_session(st.session_state.user["name"], question[:80])
        add_chat_message(session_id, "user", question)
        result = answer(question)
        generated = generate_copilot_answer(question, result["answer"], result["sources"])
        add_chat_message(session_id, "assistant", generated["answer"], result["sources"])
        log_audit(st.session_state.user["name"], "copilot_query", question)
        st.subheader("Evidence")
        st.write(generated["answer"])
        st.caption(generated["note"])
        if result["sources"]:
            st.subheader("Supporting sources")
            for source in result["sources"]:
                st.write(f"- {source}")
        st.info("Recommendations require human approval. No operational changes are performed.")
    history = list_chat_history(st.session_state.user["name"])
    if history:
        st.subheader("Recent chat history")
        for role_name, content, sources, created_at in history[:10]:
            st.caption(created_at)
            st.write(f"**{role_name}:** {content}")

elif page == "Model Insights":
    st.title("SLA Risk Prediction")
    st.warning("Demonstration model only. It has not been validated on real operational data.")
    from src.ml.sla_model import train_sla_model
    result = train_sla_model()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Precision", f"{result['precision']:.3f}")
    c2.metric("Recall", f"{result['recall']:.3f}")
    c3.metric("F1", f"{result['f1']:.3f}")
    c4.metric("ROC-AUC", f"{result['roc_auc']:.3f}" if result["roc_auc"] is not None else "N/A")
    st.write("Risk levels: Low < 0.33, Medium 0.33-0.66, High > 0.66")
    if "confusion_matrix" in result:
        st.subheader("Confusion matrix")
        st.write(pd.DataFrame(result["confusion_matrix"], index=["Actual not breached", "Actual breached"], columns=["Predicted not breached", "Predicted breached"]))
    st.subheader("Synthetic prediction storage")
    stored = pd.read_sql_query(
        "SELECT risk_level, COUNT(*) AS order_count FROM prediction_results GROUP BY risk_level",
        connect(),
    )
    if not stored.empty:
        st.bar_chart(stored.set_index("risk_level")["order_count"])

elif page == "Settings":
    st.title("Settings")
    st.write("Five personas: Operations Manager, Fulfillment Manager, Delivery Operations Manager, Regional Manager, Frontline Associate.")
    st.text_input("Application role", value=role, disabled=True)
    st.write("Database: `data/macroops.db`")
    from src.data.quality import quality_report, import_orders_csv
    st.subheader("Data quality")
    report = quality_report()
    st.json(report)
    st.subheader("Import order CSV")
    uploaded_csv = st.file_uploader("Orders CSV", type=["csv"])
    if uploaded_csv and st.button("Validate and import"):
        result = import_orders_csv(uploaded_csv.read())
        st.write(f"Imported rows: {result['imported']}")
        st.json(result["report"])
