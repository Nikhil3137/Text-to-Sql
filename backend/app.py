"""FastAPI application for Text2SQL agent."""
import os
import logging
import pandas as pd
from typing import Dict, Any
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from backend.models import (
    ConnectionRequest,
    ConnectionResponse,
    QueryRequest,
    QueryResponse,
    SchemaInfo,
    TableInfo,
    DisconnectResponse,
    ReasoningStep
)
from backend.db_manager import db_manager
from backend.agent.graph import text2sql_graph
from backend.visualization.chart_generator import chart_generator
from backend.nlp.response_generator import nl_responder
from backend.nlp.database_analyzer import db_analyzer

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Text2SQL Agent API",
    description="Natural language to SQL query generation using LangGraph and Gemini",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "text2sql-agent"}


@app.post("/connect", response_model=ConnectionResponse)
async def connect_database(request: ConnectionRequest):
    """
    Connect to a database using the provided connection string.
    """
    try:
        connection_id, success, message = db_manager.create_connection(
            request.connection_string,
            request.name
        )
        
        if not success:
            raise HTTPException(status_code=400, detail=message)
        
        # Get connection to retrieve database info
        conn = db_manager.get_connection(connection_id)
        table_count = len(conn.get_table_names()) if conn else 0
        
        # Collect table statistics (row counts)
        table_stats = []
        if conn:
            try:
                tables = conn.get_table_names()
                for table in tables[:20]:  # Limit to first 20 tables
                    try:
                        row_count = conn.get_table_row_count(table)
                        table_stats.append({"table": table, "rows": row_count})
                    except:
                        pass
            except Exception as e:
                logger.warning(f"Could not fetch table statistics: {str(e)}")
        
        # Analyze database and generate recommendations
        db_profile = None
        if conn:
            try:
                schema = conn.get_full_schema()
                db_profile = db_analyzer.analyze_database(schema, conn.database_type)
            except Exception as e:
                logger.warning(f"Database analysis failed: {str(e)}")
        
        return ConnectionResponse(
            connection_id=connection_id,
            status="connected",
            database_type=conn.database_type or "unknown",
            query_language=conn.get_query_language(),
            table_count=table_count,
            message=message,
            database_domain=db_profile.get("domain") if db_profile else None,
            database_description=db_profile.get("description") if db_profile else None,
            suggested_queries=db_profile.get("suggested_queries") if db_profile else None,
            key_metrics=db_profile.get("key_metrics") if db_profile else None,
            capabilities=db_profile.get("capabilities") if db_profile else None,
            table_statistics=table_stats  # NEW: Add table statistics
        )
    except Exception as e:
        logger.error(f"Connection failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Connection failed: {str(e)}")


@app.delete("/disconnect/{connection_id}", response_model=DisconnectResponse)
async def disconnect_database(connection_id: str):
    """
    Disconnect from a database.
    """
    success = db_manager.disconnect(connection_id)
    
    if success:
        return DisconnectResponse(
            success=True,
            message="Successfully disconnected from database"
        )
    else:
        raise HTTPException(status_code=404, detail="Connection not found")


@app.get("/connections")
async def list_connections():
    """
    List all active database connections.
    """
    return {"connections": db_manager.list_connections()}


@app.get("/schema/{connection_id}", response_model=SchemaInfo)
async def get_schema(connection_id: str):
    """
    Get database schema for a specific connection.
    """
    conn = db_manager.get_connection(connection_id)
    
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")
    
    try:
        schema = conn.get_full_schema()
        
        tables = [
            TableInfo(
                name=table["name"],
                columns=[
                    {"name": col["name"], "type": col["type"]}
                    for col in table["columns"]
                ],
                row_count=None  # Skip row count for non-SQL databases
            )
            for table in schema
        ]
        
        return SchemaInfo(
            connection_id=connection_id,
            database_type=conn.database_type or "unknown",
            tables=tables
        )
    except Exception as e:
        logger.error(f"Failed to get schema: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get schema: {str(e)}")


@app.post("/query", response_model=QueryResponse)
async def execute_query(request: QueryRequest):
    """
    Process a natural language query and return SQL + results.
    """
    # Verify connection exists
    conn = db_manager.get_connection(request.connection_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")
    
    try:
        # Initialize agent state
        initial_state = {
            "user_query": request.query,
            "connection_id": request.connection_id,
            "database_type": conn.database_type,
            "query_language": conn.get_query_language(),
            "messages": [],
            "all_tables": [],
            "relevant_tables": [],
            "schema_info": {},
            "generated_sql": None,
            "validation_result": {},
            "query_result": None,
            "row_count": None,
            "execution_time": None,
            "reasoning_steps": [],
            "error": None,
            "retry_count": 0
        }
        
        # Run the agent workflow
        logger.info(f"Processing query: {request.query}")
        final_state = text2sql_graph.invoke(initial_state)
        
        # Check for errors
        if final_state.get("error"):
            return QueryResponse(
                success=False,
                sql=final_state.get("generated_sql"),
                query_language=conn.get_query_language(),
                natural_summary=f"❌ Query failed: {final_state.get('error')}",
                results=None,
                row_count=None,
                execution_time=None,
                reasoning_steps=[
                    ReasoningStep(**step) for step in final_state.get("reasoning_steps", [])
                ],
                error=final_state["error"]
            )
        
        # Generate natural language summary
        nl_summary_data = nl_responder.generate_query_summary(
            user_query=request.query,
            sql_query=final_state.get("generated_sql", ""),
            row_count=final_state.get("row_count"),
            table_names=final_state.get("relevant_tables", []),
            database_type=conn.get_query_language()
        )
        
        # Generate result summary
        result_summary = nl_responder.generate_result_summary(
            results=final_state.get("query_result", []),
            execution_time=final_state.get("execution_time", 0)
        )
        
        # Check for empty results and enhance message
        row_count = final_state.get("row_count", 0)
        if row_count == 0:
            # Empty result - provide helpful context
            full_summary = f"✅ Query executed successfully, but returned 0 results.\n\n"
            full_summary += f"**Possible reasons:**\n"
            full_summary += f"- The data you're looking for doesn't exist in the database\n"
            full_summary += f"- The filter conditions are too restrictive\n"
            full_summary += f"- The table might be empty\n\n"
            full_summary += f"**Suggestions:**\n"
            full_summary += f"- Try: 'Show me all data from {final_state.get('relevant_tables', ['the table'])[0]}'\n"
            full_summary += f"- Try: 'What distinct values exist in the role column?'\n"
            full_summary += f"- Try: 'How many total rows are in {final_state.get('relevant_tables', ['the table'])[0]}?'"
        else:
            # Combine summaries - simpler format
            full_summary = nl_summary_data["summary"] if nl_summary_data.get("summary") else result_summary
        
        # Return successful response with HITL fields
        return QueryResponse(
            success=True,
            sql=final_state.get("generated_sql"),
            query_language=conn.get_query_language(),
            natural_summary=full_summary,
            approval_message=nl_summary_data.get("approval_message"),
            suggested_actions=nl_summary_data.get("suggested_actions"),
            visualization_prompt=None,  # No automatic visualization prompt
            results=final_state.get("query_result"),
            row_count=final_state.get("row_count"),
            execution_time=final_state.get("execution_time"),
            chart_config=None,  # No automatic chart generation
            chart_type=None,
            reasoning_steps=[
                ReasoningStep(**step) for step in final_state.get("reasoning_steps", [])
            ],
            error=None
        )
        
    except Exception as e:
        logger.error(f"Query processing failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Query processing failed: {str(e)}")


@app.post("/visualize")
async def generate_visualization(request: Dict[str, Any]):
    """
    Generate visualization options for query results.
    Called when user explicitly requests visualization.
    """
    try:
        results = request.get("results", [])
        
        if not results or len(results) == 0:
            raise HTTPException(status_code=400, detail="No results to visualize")
        
        # Generate multiple chart options
        chart_options = {}
        
        try:
            # Try to generate different chart types
            from backend.visualization.chart_generator import chart_generator
            
            # Auto-detect best chart
            auto_chart = chart_generator.generate_chart(results)
            if auto_chart:
                chart_options["recommended"] = {
                    "config": auto_chart,
                    "type": auto_chart.get('data', [{}])[0].get('type', 'bar'),
                    "description": "Recommended visualization based on your data"
                }
            
            # Generate alternative chart types if data supports it
            df = pd.DataFrame(results)
            
            # Bar chart option
            if len(df.columns) >= 2:
                chart_options["bar"] = {
                    "type": "bar",
                    "description": "Compare values across categories"
                }
            
            # Line chart option (if there's a time/sequence column)
            chart_options["line"] = {
                "type": "line",
                "description": "Show trends over time or sequence"
            }
            
            # Pie chart option (if there are categorical and numeric columns)
            if len(df.columns) >= 2:
                chart_options["pie"] = {
                    "type": "pie",
                    "description": "Show proportions and percentages"
                }
            
            # Table option (always available)
            chart_options["table"] = {
                "type": "table",
                "description": "View data in tabular format"
            }
            
        except Exception as e:
            logger.warning(f"Chart generation failed: {str(e)}")
            chart_options = {
                "table": {
                    "type": "table",
                    "description": "View data in tabular format"
                }
            }
        
        return {
            "success": True,
            "chart_options": chart_options,
            "message": "Select a visualization type to view your data"
        }
        
    except Exception as e:
        logger.error(f"Visualization generation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Visualization failed: {str(e)}")



if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
