
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from services import web_search, database_search
from database import test_connection, get_table_metadata


# =====================================
# FASTAPI APPLICATION
# =====================================

app = FastAPI(
    title="AI Search and Database Assistant",
    description="Web Search and Database Retrieval using LangChain",
    version="2.0"
)


# =====================================
# REQUEST MODELS
# =====================================

class SearchRequest(BaseModel):

    query: str = Field(
        min_length=1,
        max_length=500
    )


class DatabaseRequest(BaseModel):

    condition: str = Field(
        min_length=1,
        max_length=500
    )

    table_name: str = Field(
        min_length=1,
        max_length=100
    )


# =====================================
# HOME API
# =====================================

@app.get("/")
def home():

    return {
        "message": "AI Search and Database API is running"
    }


# =====================================
# DATABASE HEALTH API
# =====================================

@app.get("/health")
def health():

    try:

        version = test_connection()

        return {
            "status": "connected",
            "database": "Supabase PostgreSQL",
            "version": version
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# =====================================
# GET TABLES AND COLUMNS API
# =====================================

@app.get("/tables")
def get_tables():

    try:

        metadata = get_table_metadata()

        return {
            "success": True,
            "tables": metadata
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# =====================================
# WEB SEARCH API
# =====================================

@app.post("/search")
def search(request: SearchRequest):

    try:

        result = web_search(request.query)

        return {
            "success": True,
            "result": result
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# =====================================
# DATABASE QUERY API
# =====================================

@app.post("/db-query")
def db_query(request: DatabaseRequest):

    try:

        result = database_search(
            request.condition,
            request.table_name
        )

        return {
            "success": True,
            "data": result
        }

    except ValueError as e:

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )
