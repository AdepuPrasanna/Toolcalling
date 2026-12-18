
import re

import sqlglot
from sqlglot import exp

from sqlalchemy import text

from ddgs import DDGS

from langchain_core.tools import Tool
from langchain_groq import ChatGroq
from langchain_community.utilities import SQLDatabase

from config import GROQ_API_KEY
from database import engine, get_table_metadata


# =====================================
# GROQ LLM
# =====================================

def get_llm():

    return ChatGroq(
        model="openai/gpt-oss-120b",
        temperature=0,
        api_key=GROQ_API_KEY
    )


# =====================================
# DUCKDUCKGO WEB SEARCH
# =====================================

def duckduckgo_search(query):

    try:

        with DDGS() as ddgs:

            results = list(
                ddgs.text(
                    query,
                    max_results=5
                )
            )

        output = []

        for item in results:

            output.append({
                "title": item.get("title"),
                "url": item.get("href"),
                "description": item.get("body")
            })

        return output

    except Exception as e:

        raise RuntimeError(
            f"Search error: {str(e)}"
        )


# =====================================
# LANGCHAIN WEB SEARCH TOOL
# =====================================

web_search_tool = Tool(
    name="DuckDuckGo_Search",
    func=duckduckgo_search,
    description=(
        "Search the internet using DuckDuckGo. "
        "Input should be a search query."
    )
)


def web_search(query):

    if not query.strip():
        raise ValueError("Search query cannot be empty")

    return web_search_tool.invoke(query)


# =====================================
# SQL VALIDATION
# =====================================

def validate_sql(sql_query, table_name, metadata):

    try:

        statements = sqlglot.parse(
            sql_query,
            read="postgres"
        )

        if len(statements) != 1 or statements[0] is None:
            raise ValueError("Only one SQL statement is allowed")

        parsed = statements[0]

        # Only SELECT is allowed
        if not isinstance(parsed, exp.Select):
            raise ValueError("Only SELECT queries are allowed")

        # Restrict complex nested queries and joins
        if (
            parsed.find(exp.Subquery)
            or parsed.find(exp.Join)
            or parsed.args.get("with")
        ):
            raise ValueError(
                "Only simple SELECT queries on one table are allowed"
            )

        # Check table references
        tables = list(parsed.find_all(exp.Table))

        if not tables:
            raise ValueError("A table reference is required")

        if len(tables) != 1:
            raise ValueError("Only one table is allowed")

        selected = tables[0]

        if selected.name.lower() != table_name.lower():
            raise ValueError("Access to this table is not allowed")

        if selected.db and selected.db.lower() != "public":
            raise ValueError("Invalid database schema")

        # Get actual available columns
        available_columns = {
            column["name"].lower()
            for column in metadata[table_name]
        }

        # Allow table name or alias as column qualifier
        allowed_qualifiers = {table_name.lower()}

        if selected.alias:
            allowed_qualifiers.add(selected.alias.lower())

        # Allow SELECT aliases in ORDER BY
        select_aliases = {
            item.alias.lower()
            for item in parsed.expressions
            if isinstance(item, exp.Alias)
        }

        # Validate columns
        for column in parsed.find_all(exp.Column):

            column_name = column.name.lower()

            if column_name == "*":
                continue

            if column_name in select_aliases:
                continue

            if column.table:
                if column.table.lower() not in allowed_qualifiers:
                    raise ValueError("Invalid table reference")

            if column_name not in available_columns:
                raise ValueError(
                    f"Data not available: column '{column.name}' "
                    f"does not exist in the selected table."
                )

        # Enforce maximum 100 records
        parsed = parsed.limit(100)

        return parsed.sql(dialect="postgres")

    except sqlglot.errors.ParseError:

        raise ValueError("Generated SQL is invalid.")


# =====================================
# DATABASE SEARCH USING LANGCHAIN
# =====================================

def database_search(condition, table_name):

    if not condition.strip():
        raise ValueError("Database condition cannot be empty")

    if not table_name.strip():
        raise ValueError("Please select a table")

    # Retrieve actual database metadata
    metadata = get_table_metadata()

    if table_name not in metadata:
        raise ValueError("Selected table does not exist")

    # =================================
    # LANGCHAIN DATABASE CONNECTION
    # =================================

    db = SQLDatabase(
        engine,
        schema="public",
        include_tables=[table_name],
        sample_rows_in_table_info=0
    )

    # Get selected table schema
    schema = db.get_table_info()

    # =================================
    # GROQ SQL GENERATION
    # =================================

    llm = get_llm()

    prompt = f"""
You are an expert PostgreSQL SQL query generator.

DATABASE SCHEMA:
{schema}

SELECTED TABLE:
{table_name}

USER REQUEST:
{condition}

YOUR TASK:

Generate one PostgreSQL SELECT query using only the selected table.

STRICT RULES:

1. Only SELECT queries are allowed.
2. Use only the selected table: {table_name}.
3. Use only columns available in the given schema.
4. Do not use JOIN operations.
5. Do not use subqueries or CTEs.
6. Never generate INSERT, UPDATE or DELETE.
7. Never generate DROP, ALTER or CREATE.
8. Do not access other tables.
9. Limit results to 100 records.
10. Return only SQL without Markdown.

IMPORTANT:

If the requested information requires a column that does not
exist in the selected table, return exactly:

DATA_NOT_AVAILABLE

If the requested information can be retrieved, generate SQL.
"""

    response = llm.invoke(prompt)

    sql_query = response.content

    if not isinstance(sql_query, str):
        raise ValueError("Unexpected response from AI model")

    sql_query = sql_query.strip()

    # Remove Markdown SQL formatting
    sql_query = re.sub(
        r"^```(?:sql)?\s*|\s*```$",
        "",
        sql_query,
        flags=re.IGNORECASE
    ).strip()

    # Check unavailable information
    if sql_query == "DATA_NOT_AVAILABLE":

        return {
            "sql_query": "Not generated",
            "records": [],
            "message": "Data not available in the selected table."
        }

    # =================================
    # VALIDATE SQL
    # =================================

    sql_query = validate_sql(
        sql_query,
        table_name,
        metadata
    )

    # =================================
    # EXECUTE READ-ONLY QUERY
    # =================================

    with engine.connect() as connection:

        with connection.begin():

            connection.execute(
                text("SET TRANSACTION READ ONLY")
            )

            connection.execute(
                text("SET LOCAL statement_timeout = '10000ms'")
            )

            result = connection.execute(
                text(sql_query)
            )

            records = [
                dict(row._mapping)
                for row in result.fetchmany(100)
            ]

    # =================================
    # RETURN RESULTS
    # =================================

    if not records:

        return {
            "sql_query": sql_query,
            "records": [],
            "message": "Data not available."
        }

    return {
        "sql_query": sql_query,
        "records": records,
        "message": "Data retrieved successfully."
    }
