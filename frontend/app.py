
import streamlit as st
import requests
import pandas as pd


# =====================================
# CONFIGURATION
# =====================================

API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="AI Search & DB Assistant",
    page_icon="🤖",
    layout="wide"
)


# =====================================
# SESSION STATE
# =====================================

if "selected_table" not in st.session_state:
    st.session_state.selected_table = None


def select_table(table_name):

    st.session_state.selected_table = table_name


# =====================================
# SIDEBAR
# =====================================

st.sidebar.title("AI Assistant")

page = st.sidebar.radio(
    "Navigation",
    ["Dashboard"]
)


# =====================================
# WEB SEARCH DIALOG
# =====================================

@st.dialog("Web Search")
def web_search_dialog():

    query = st.text_input(
        "Enter your search query",
        placeholder="Example: Latest AI technologies"
    )

    if st.button("Search", use_container_width=True):

        if not query.strip():

            st.warning("Please enter a search query.")

        else:

            try:

                with st.spinner("Searching the web..."):

                    response = requests.post(
                        f"{API_URL}/search",
                        json={
                            "query": query
                        },
                        timeout=60
                    )

                if response.status_code == 200:

                    result = response.json()

                    st.subheader("Search Results")

                    for item in result["result"]:

                        st.markdown(
                            f"### {item['title']}"
                        )

                        st.write(item["description"])

                        st.markdown(
                            f"[Visit Website]({item['url']})"
                        )

                        st.divider()

                    if not result["result"]:
                        st.info("No search results found.")

                else:

                    st.error(
                        response.json().get(
                            "detail",
                            "Search failed"
                        )
                    )

            except requests.RequestException as e:

                st.error(
                    f"Backend connection error: {e}"
                )


# =====================================
# DATABASE DIALOG
# =====================================

@st.dialog("Database Calling")
def database_dialog():

    # User condition
    condition = st.text_input(
        "Enter database retrieval condition",
        placeholder="Example: Find employees in IT department"
    )

    st.divider()

    st.subheader("Available Database Tables")

    # =================================
    # FETCH TABLES FROM SUPABASE
    # =================================

    try:

        response = requests.get(
            f"{API_URL}/tables",
            timeout=30
        )

        if response.status_code != 200:

            st.error(
                response.json().get(
                    "detail",
                    "Unable to retrieve database tables."
                )
            )

            return

        tables = response.json()["tables"]

        if not tables:

            st.warning("No database tables found.")

            return

        # Reset selection if the selected table no longer exists
        if st.session_state.selected_table not in tables:

            st.session_state.selected_table = next(iter(tables))

        st.caption(
            "Hover over a table name to see its available columns. "
            "Click a table to select it."
        )

        # =================================
        # DISPLAY TABLE BUTTONS
        # =================================

        table_names = list(tables.keys())

        columns = st.columns(
            min(len(table_names), 3)
        )

        for index, table_name in enumerate(table_names):

            table_columns = tables[table_name]

            column_names = ", ".join(
                column["name"]
                for column in table_columns
            )

            tooltip = (
                f"Available columns: {column_names}"
            )

            with columns[index % len(columns)]:

                is_selected = (
                    st.session_state.selected_table
                    == table_name
                )

                st.button(
                    f"📁 {table_name}",
                    key=f"table_{table_name}",
                    help=tooltip,
                    type="primary" if is_selected else "secondary",
                    use_container_width=True,
                    on_click=select_table,
                    args=(table_name,)
                )

        st.divider()

        # =================================
        # SHOW SELECTED TABLE
        # =================================

        selected_table = st.session_state.selected_table

        if selected_table:

            st.success(
                f"Selected table: {selected_table}"
            )

            with st.expander(
                f"View {selected_table} columns",
                expanded=True
            ):

                for column in tables[selected_table]:

                    st.write(
                        f"• **{column['name']}** "
                        f"({column['type']})"
                    )

        # =================================
        # SUBMIT DATABASE QUERY
        # =================================

        if st.button(
            "Submit",
            use_container_width=True
        ):

            if not condition.strip():

                st.warning(
                    "Please enter a database condition."
                )

            elif not selected_table:

                st.warning(
                    "Please select a database table."
                )

            else:

                try:

                    with st.spinner(
                        "LangChain is generating your SQL query..."
                    ):

                        response = requests.post(
                            f"{API_URL}/db-query",
                            json={
                                "condition": condition,
                                "table_name": selected_table
                            },
                            timeout=90
                        )

                    if response.status_code == 200:

                        result = response.json()["data"]

                        st.divider()

                        st.subheader("Generated SQL")

                        st.code(
                            result["sql_query"],
                            language="sql"
                        )

                        st.subheader("Retrieved Records")

                        records = result["records"]

                        if records:

                            df = pd.DataFrame(records)

                            st.dataframe(
                                df,
                                use_container_width=True
                            )

                            st.success(
                                result["message"]
                            )

                        else:

                            st.info(
                                "Data not available."
                            )

                    else:

                        error_message = response.json().get(
                            "detail",
                            "Database query failed."
                        )

                        if "Data not available" in error_message:
                            st.info(error_message)
                        else:
                            st.error(error_message)

                except requests.RequestException as e:

                    st.error(
                        f"Backend connection error: {e}"
                    )

    except requests.RequestException as e:

        st.error(
            f"Unable to connect to backend: {e}"
        )


# =====================================
# DASHBOARD
# =====================================

if page == "Dashboard":

    st.title("AI Search & Database Assistant")

    st.write(
        "Perform web searches and retrieve database "
        "records using natural language."
    )

    st.divider()

    col1, col2 = st.columns(2)

    # =================================
    # WEB SEARCH
    # =================================

    with col1:

        st.subheader("🌐 Web Search")

        st.write(
            "Search information from the internet."
        )

        if st.button(
            "Web Search",
            use_container_width=True
        ):

            web_search_dialog()

    # =================================
    # DATABASE CALLING
    # =================================

    with col2:

        st.subheader("🗄️ DB Calling")

        st.write(
            "Retrieve database records using conditions."
        )

        if st.button(
            "DB Calling",
            use_container_width=True
        ):

            database_dialog()
