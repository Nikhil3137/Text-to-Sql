"""Natural language response generator for human-friendly interactions."""
from typing import Dict, List, Any, Optional
import logging

logger = logging.getLogger(__name__)


class NaturalLanguageResponder:
    """Generates conversational, human-friendly responses."""
    
    def generate_query_summary(self, 
                               user_query: str,
                               sql_query: str,
                               row_count: Optional[int],
                               table_names: List[str],
                               database_type: str = "SQL") -> Dict[str, Any]:
        """
        Generate a natural language summary of what the query will do.
        
        Args:
            user_query: Original user question
            sql_query: Generated SQL/MQL/etc query
            row_count: Estimated number of results
            table_names: Tables being queried
            database_type: Type of database
            
        Returns:
            Dictionary with natural language summary and suggestions
        """
        # Determine query intent
        intent = self._detect_query_intent(user_query, sql_query)
        
        # Generate summary based on intent
        if intent == "count":
            summary = self._generate_count_summary(user_query, row_count)
        elif intent == "list":
            summary = self._generate_list_summary(user_query, row_count, table_names)
        elif intent == "aggregate":
            summary = self._generate_aggregate_summary(user_query, table_names)
        else:
            summary = self._generate_generic_summary(user_query, row_count, table_names)
        
        # Generate suggestions
        suggestions = self._generate_suggestions(intent, row_count)
        
        # Create approval message
        approval_msg = self._create_approval_message(row_count, database_type)
        
        return {
            "summary": summary,
            "approval_message": approval_msg,
            "suggested_actions": suggestions["actions"],
            "visualization_options": suggestions["visualizations"],
            "intent": intent
        }
    
    def _detect_query_intent(self, user_query: str, sql_query: str) -> str:
        """Detect what the user is trying to do."""
        user_lower = user_query.lower()
        sql_lower = sql_query.lower()
        
        if any(word in user_lower for word in ["how many", "count", "number of"]):
            return "count"
        elif "group by" in sql_lower or "sum" in sql_lower or "avg" in sql_lower:
            return "aggregate"
        elif any(word in user_lower for word in ["show", "list", "get", "find", "all"]):
            return "list"
        elif any(word in user_lower for word in ["top", "best", "highest", "lowest"]):
            return "ranking"
        else:
            return "generic"
    
    def _generate_count_summary(self, user_query: str, row_count: Optional[int]) -> str:
        """Generate summary for count queries."""
        if row_count is not None:
            return f"I found {row_count:,} records matching your query."
        else:
            return "I'll count the records matching your criteria."
    
    def _generate_list_summary(self, user_query: str, row_count: Optional[int], tables: List[str]) -> str:
        """Generate summary for list queries."""
        table_str = ", ".join(tables) if len(tables) <= 2 else f"{tables[0]} and {len(tables)-1} other tables"
        
        if row_count is not None and row_count > 0:
            summary = f"I'll retrieve {row_count:,} records from {table_str}."
        else:
            summary = f"I'll search for data in {table_str}."
        
        return summary
    
    def _generate_aggregate_summary(self, user_query: str, tables: List[str]) -> str:
        """Generate summary for aggregate queries."""
        table_str = ', '.join(tables)
        return f"I'll analyze and summarize your data from {table_str} to give you aggregated insights."
    
    def _generate_generic_summary(self, user_query: str, row_count: Optional[int], tables: List[str]) -> str:
        """Generate generic summary."""
        table_str = ", ".join(tables) if tables else "your database"
        return f"I'll query {table_str} to answer: {user_query}"
    
    def _create_approval_message(self, row_count: Optional[int], database_type: str) -> str:
        """Create user-friendly approval message."""
        if row_count and row_count > 10000:
            return f"⚠️ **Heads up!** This will return {row_count:,} records. That's quite a lot!\n\n" \
                   f"I recommend filtering the data or creating a summary dashboard instead.\n\n" \
                   f"**What would you like to do?**"
        elif row_count and row_count > 1000:
            return f"📋 This will return {row_count:,} records.\n\n**What would you like to do?**"
        else:
            return "**What would you like to do?**"
    
    def _generate_suggestions(self, intent: str, row_count: Optional[int]) -> Dict[str, List[str]]:
        """Generate suggested actions and visualizations."""
        actions = []
        visualizations = []
        
        # Suggest actions based on intent
        if intent == "count":
            actions = ["show_number", "visualize_trend"]
            visualizations = ["trend_over_time", "comparison_chart"]
        elif intent == "list":
            if row_count and row_count > 100:
                actions = ["show_sample", "visualize", "filter"]
                visualizations = ["distribution", "top_items", "trends"]
            else:
                actions = ["show_data", "visualize", "export"]
                visualizations = ["distribution", "comparison"]
        elif intent == "aggregate":
            actions = ["visualize", "show_data", "export"]
            visualizations = ["bar_chart", "pie_chart", "trend_line"]
        else:
            actions = ["show_data", "visualize"]
            visualizations = ["auto_detect"]
        
        return {
            "actions": actions,
            "visualizations": visualizations
        }
    
    def generate_visualization_prompt(self, 
                                     results: List[Dict[str, Any]],
                                     row_count: int) -> str:
        """
        Generate a prompt asking if user wants to visualize data.
        
        Args:
            results: Query results
            row_count: Number of rows
            
        Returns:
            Natural language prompt
        """
        prompt = "💭 **Would you like to visualize this data?**\n\n"
        prompt += "I can create charts to help you understand patterns:\n"
        
        # Analyze data to suggest specific visualizations
        if row_count > 0 and results:
            columns = list(results[0].keys())
            
            suggestions = []
            if any("region" in col.lower() or "category" in col.lower() for col in columns):
                suggestions.append("- Distribution by category/region")
            if any("date" in col.lower() or "time" in col.lower() for col in columns):
                suggestions.append("- Trends over time")
            if len([c for c in columns if self._is_numeric_column_name(c)]) >= 2:
                suggestions.append("- Correlation analysis")
            
            if suggestions:
                prompt += "\n".join(suggestions)
            else:
                prompt += "- Visual patterns and insights\n- Data distribution\n- Key metrics"
        
        return prompt
    
    def _is_numeric_column_name(self, col_name: str) -> bool:
        """Check if column name suggests numeric data."""
        numeric_keywords = ["amount", "total", "count", "price", "quantity", "revenue", "sales", "cost"]
        return any(keyword in col_name.lower() for keyword in numeric_keywords)
    
    def generate_result_summary(self, 
                                results: List[Dict[str, Any]],
                                execution_time: float) -> str:
        """
        Generate a simple summary of query results.
        
        Args:
            results: Query results
            execution_time: Time taken to execute
            
        Returns:
            Natural language summary
        """
        if len(results) > 0:
            return "Query executed successfully!"
        else:
            return "Query executed successfully! No results found."


# Global instance
nl_responder = NaturalLanguageResponder()
