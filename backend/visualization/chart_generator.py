"""Automatic chart generation from query results."""
from typing import Dict, List, Any, Optional
import logging
from datetime import datetime, date

logger = logging.getLogger(__name__)


class ChartGenerator:
    """Generates Plotly chart configurations from query results."""
    
    def __init__(self):
        self.chart_types = ['bar', 'line', 'pie', 'scatter', 'histogram', 'table']
    
    def generate_chart(self, results: List[Dict[str, Any]], 
                      chart_type: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Generate a Plotly chart configuration from query results.
        
        Args:
            results: List of result dictionaries
            chart_type: Optional chart type (auto-detect if None)
            
        Returns:
            Plotly chart configuration dict or None if no suitable chart
        """
        if not results or len(results) == 0:
            return None
        
        # Auto-detect chart type if not specified
        if chart_type is None:
            chart_type = self._detect_chart_type(results)
        
        if chart_type == 'bar':
            return self._generate_bar_chart(results)
        elif chart_type == 'line':
            return self._generate_line_chart(results)
        elif chart_type == 'pie':
            return self._generate_pie_chart(results)
        elif chart_type == 'scatter':
            return self._generate_scatter_chart(results)
        elif chart_type == 'histogram':
            return self._generate_histogram(results)
        else:
            return None
    
    def _detect_chart_type(self, results: List[Dict[str, Any]]) -> str:
        """
        Auto-detect the best chart type for the data.
        
        Logic:
        - Single numeric column → Histogram
        - Category + numeric → Bar chart
        - Time series → Line chart
        - Two numeric columns → Scatter plot
        - Category counts → Pie chart
        """
        if not results:
            return 'table'
        
        first_row = results[0]
        columns = list(first_row.keys())
        
        if len(columns) < 2:
            # Single column - histogram if numeric
            if self._is_numeric_column(results, columns[0]):
                return 'histogram'
            return 'table'
        
        # Analyze column types
        numeric_cols = [col for col in columns if self._is_numeric_column(results, col)]
        categorical_cols = [col for col in columns if not self._is_numeric_column(results, col)]
        time_cols = [col for col in columns if self._is_time_column(results, col)]
        
        # Time series: time column + numeric column
        if time_cols and numeric_cols:
            return 'line'
        
        # Scatter plot: two numeric columns
        if len(numeric_cols) >= 2:
            return 'scatter'
        
        # Bar chart: one categorical + one numeric
        if categorical_cols and numeric_cols:
            # Pie chart if small number of categories
            if len(results) <= 10:
                return 'pie'
            return 'bar'
        
        return 'table'
    
    def _is_numeric_column(self, results: List[Dict[str, Any]], column: str) -> bool:
        """Check if a column contains numeric data."""
        try:
            sample_values = [row.get(column) for row in results[:10] if row.get(column) is not None]
            if not sample_values:
                return False
            
            # Check if values are numeric
            for val in sample_values:
                if not isinstance(val, (int, float)):
                    return False
            return True
        except:
            return False
    
    def _is_time_column(self, results: List[Dict[str, Any]], column: str) -> bool:
        """Check if a column contains time/date data."""
        try:
            sample_values = [row.get(column) for row in results[:10] if row.get(column) is not None]
            if not sample_values:
                return False
            
            # Check if values are dates or timestamps
            for val in sample_values:
                if isinstance(val, (datetime, date)):
                    return True
                # Check if string looks like a date
                if isinstance(val, str) and any(sep in val for sep in ['-', '/', ':']):
                    return True
            return False
        except:
            return False
    
    def _generate_bar_chart(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate a bar chart configuration."""
        columns = list(results[0].keys())
        
        # Find categorical and numeric columns
        categorical_col = None
        numeric_col = None
        
        for col in columns:
            if self._is_numeric_column(results, col):
                numeric_col = col
            else:
                categorical_col = col
        
        if not categorical_col or not numeric_col:
            # Fallback: use first two columns
            categorical_col = columns[0]
            numeric_col = columns[1] if len(columns) > 1 else columns[0]
        
        x_values = [row.get(categorical_col, '') for row in results]
        y_values = [row.get(numeric_col, 0) for row in results]
        
        return {
            'data': [{
                'type': 'bar',
                'x': x_values,
                'y': y_values,
                'name': numeric_col,
                'marker': {'color': '#636EFA'}
            }],
            'layout': {
                'title': f'{numeric_col} by {categorical_col}',
                'xaxis': {'title': categorical_col},
                'yaxis': {'title': numeric_col},
                'template': 'plotly_white'
            }
        }
    
    def _generate_line_chart(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate a line chart configuration."""
        columns = list(results[0].keys())
        
        # Find time and numeric columns
        time_col = None
        numeric_col = None
        
        for col in columns:
            if self._is_time_column(results, col):
                time_col = col
            elif self._is_numeric_column(results, col):
                numeric_col = col
        
        if not time_col or not numeric_col:
            # Fallback: use first two columns
            time_col = columns[0]
            numeric_col = columns[1] if len(columns) > 1 else columns[0]
        
        x_values = [row.get(time_col, '') for row in results]
        y_values = [row.get(numeric_col, 0) for row in results]
        
        return {
            'data': [{
                'type': 'scatter',
                'mode': 'lines+markers',
                'x': x_values,
                'y': y_values,
                'name': numeric_col,
                'line': {'color': '#636EFA'}
            }],
            'layout': {
                'title': f'{numeric_col} over {time_col}',
                'xaxis': {'title': time_col},
                'yaxis': {'title': numeric_col},
                'template': 'plotly_white'
            }
        }
    
    def _generate_pie_chart(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate a pie chart configuration."""
        columns = list(results[0].keys())
        
        # Find categorical and numeric columns
        categorical_col = None
        numeric_col = None
        
        for col in columns:
            if self._is_numeric_column(results, col):
                numeric_col = col
            else:
                categorical_col = col
        
        if not categorical_col or not numeric_col:
            categorical_col = columns[0]
            numeric_col = columns[1] if len(columns) > 1 else columns[0]
        
        labels = [row.get(categorical_col, '') for row in results]
        values = [row.get(numeric_col, 0) for row in results]
        
        return {
            'data': [{
                'type': 'pie',
                'labels': labels,
                'values': values,
                'hole': 0.3  # Donut chart
            }],
            'layout': {
                'title': f'Distribution of {numeric_col} by {categorical_col}',
                'template': 'plotly_white'
            }
        }
    
    def _generate_scatter_chart(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate a scatter plot configuration."""
        columns = list(results[0].keys())
        numeric_cols = [col for col in columns if self._is_numeric_column(results, col)]
        
        if len(numeric_cols) < 2:
            # Fallback to first two columns
            x_col = columns[0]
            y_col = columns[1] if len(columns) > 1 else columns[0]
        else:
            x_col = numeric_cols[0]
            y_col = numeric_cols[1]
        
        x_values = [row.get(x_col, 0) for row in results]
        y_values = [row.get(y_col, 0) for row in results]
        
        return {
            'data': [{
                'type': 'scatter',
                'mode': 'markers',
                'x': x_values,
                'y': y_values,
                'marker': {'size': 10, 'color': '#636EFA'}
            }],
            'layout': {
                'title': f'{y_col} vs {x_col}',
                'xaxis': {'title': x_col},
                'yaxis': {'title': y_col},
                'template': 'plotly_white'
            }
        }
    
    def _generate_histogram(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate a histogram configuration."""
        columns = list(results[0].keys())
        numeric_col = None
        
        for col in columns:
            if self._is_numeric_column(results, col):
                numeric_col = col
                break
        
        if not numeric_col:
            numeric_col = columns[0]
        
        values = [row.get(numeric_col, 0) for row in results]
        
        return {
            'data': [{
                'type': 'histogram',
                'x': values,
                'marker': {'color': '#636EFA'}
            }],
            'layout': {
                'title': f'Distribution of {numeric_col}',
                'xaxis': {'title': numeric_col},
                'yaxis': {'title': 'Frequency'},
                'template': 'plotly_white'
            }
        }


# Global chart generator instance
chart_generator = ChartGenerator()
