"""LLM-powered database analyzer for intelligent profiling and recommendations."""
from typing import Dict, List, Any, Optional
import logging
import json
import os
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

logger = logging.getLogger(__name__)

# Lazy initialization of Gemini LLM to ensure environment variables are loaded
_llm = None

def get_llm():
    """Get or initialize the Gemini LLM instance."""
    global _llm
    if _llm is None:
        api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY or GEMINI_API_KEY environment variable must be set")
        _llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            temperature=0.3,
            google_api_key=api_key
        )
    return _llm


class DatabaseAnalyzer:
    """LLM-powered database analyzer for intelligent profiling."""
    
    def analyze_database(self, 
                        schema: List[Dict[str, Any]], 
                        database_type: str) -> Dict[str, Any]:
        """
        Analyze database structure using LLM for intelligent insights.
        
        Args:
            schema: Database schema information
            database_type: Type of database (sqlite, postgresql, etc.)
            
        Returns:
            Dictionary with database profile and recommendations
        """
        # Extract table information
        tables = [table["name"] for table in schema]
        total_tables = len(tables)
        
        # Format schema for LLM
        schema_text = self._format_schema_for_llm(schema)
        
        # Use LLM to analyze database
        analysis = self._llm_analyze_database(schema_text, database_type, tables)
        
        # Generate query suggestions using LLM
        suggested_queries = self._llm_generate_suggestions(schema_text, analysis.get("domain", "General"))
        
        return {
            "domain": analysis.get("domain", "General Business"),
            "description": analysis.get("description", f"A database with {total_tables} tables"),
            "total_tables": total_tables,
            "table_summaries": analysis.get("table_summaries", {}),
            "key_metrics": analysis.get("key_metrics", []),
            "suggested_queries": suggested_queries,
            "capabilities": analysis.get("capabilities", [])
        }
    
    def _format_schema_for_llm(self, schema: List[Dict[str, Any]]) -> str:
        """Format schema in a readable way for LLM."""
        schema_text = ""
        for table in schema:
            table_name = table["name"]
            columns = table.get("columns", [])
            
            schema_text += f"\nTable: {table_name}\n"
            schema_text += "Columns:\n"
            for col in columns:
                col_type = col.get("type", "unknown")
                nullable = "NULL" if col.get("nullable", True) else "NOT NULL"
                schema_text += f"  - {col['name']} ({col_type}) {nullable}\n"
        
        return schema_text
    
    def _llm_analyze_database(self, schema_text: str, db_type: str, tables: List[str]) -> Dict[str, Any]:
        """Use LLM to analyze database and generate insights."""
        
        system_prompt = """You are a database expert analyzing database schemas. 
            Given a database schema, provide intelligent insights about the database.

            Respond with ONLY a JSON object with these fields:
            {
            "domain": "The business domain (e.g., E-commerce, HR, Finance, Sales, Healthcare, etc.)",
            "description": "A natural language description of what this database contains (1-2 sentences)",
            "table_summaries": {
                "table_name": "Brief description of what this table stores"
            },
            "key_metrics": ["List of 3-5 key metrics available in this database"],
            "capabilities": ["List of 3-5 things users can analyze with this data"]
            }

            Be specific and insightful. Focus on business value, not technical details."""

        user_prompt = f"""Database Type: {db_type}

Schema:
{schema_text}

Analyze this database and provide insights."""

        try:
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt)
            ]
            
            response = get_llm().invoke(messages)
            
            # Parse JSON response
            response_text = response.content.strip()
            if response_text.startswith("```json"):
                response_text = response_text.split("```json")[1].split("```")[0].strip()
            elif response_text.startswith("```"):
                response_text = response_text.split("```")[1].split("```")[0].strip()
            
            analysis = json.loads(response_text)
            logger.info(f"LLM database analysis: {analysis.get('domain')}")
            return analysis
            
        except Exception as e:
            logger.error(f"LLM analysis failed: {str(e)}")
            # Fallback to basic analysis
            return {
                "domain": "General Business",
                "description": f"A database with {len(tables)} tables: {', '.join(tables[:3])}",
                "table_summaries": {t: "Data storage table" for t in tables},
                "key_metrics": ["Data counts", "Basic statistics"],
                "capabilities": ["Data exploration", "Query execution", "Visual analytics"]
            }
    
    def _llm_generate_suggestions(self, schema_text: str, domain: str) -> List[Dict[str, str]]:
        """Use LLM to generate smart query suggestions."""
        
        system_prompt = f"""You are a data analyst helping users explore a {domain} database.
Generate 12 relevant, specific questions that users would want to ask about this data.

Respond with ONLY a JSON array of objects with this format:
[
  {{
    "category": "Category name (Overview/Trends/Analysis/Performance/etc.)",
    "query": "Natural language question",
    "icon": "Emoji icon (📊/📈/💰/👥/�/etc.)"
  }}
]

Make questions:
- Specific to the actual tables and columns
- Actionable and business-focused
- Varied (counts, trends, comparisons, rankings)
- Easy to understand
- Relevant to the {domain} domain"""

        user_prompt = f"""Schema:
{schema_text}

Generate 12 smart questions users would ask about this data."""

        try:
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt)
            ]
            
            response = get_llm().invoke(messages)
            
            # Parse JSON response
            response_text = response.content.strip()
            if response_text.startswith("```json"):
                response_text = response_text.split("```json")[1].split("```")[0].strip()
            elif response_text.startswith("```"):
                response_text = response_text.split("```")[1].split("```")[0].strip()
            
            suggestions = json.loads(response_text)
            logger.info(f"Generated {len(suggestions)} LLM-powered query suggestions")
            return suggestions[:12]  # Limit to 12
            
        except Exception as e:
            logger.error(f"LLM suggestion generation failed: {str(e)}")
            # Fallback to basic suggestions
            return [
                {"category": "Overview", "query": "Show me a summary of the data", "icon": "📊"},
                {"category": "Exploration", "query": "What tables do you have?", "icon": "🔍"},
                {"category": "Analysis", "query": "Show me some statistics", "icon": "📈"}
            ]


# Global instance
db_analyzer = DatabaseAnalyzer()
