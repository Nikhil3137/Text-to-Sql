# Text2SQL Agent 🔍

Transform natural language questions into SQL queries using AI-powered agents.

## 🌟 Features

- **🔗 Dynamic Database Support**: Connect to SQLite, PostgreSQL, or MySQL databases
- **🤖 AI-Powered SQL Generation**: Uses Google Gemini via LangGraph for intelligent query generation
- **🔍 Automatic Schema Introspection**: Automatically understands your database structure
- **✅ SQL Validation**: Safety checks to prevent destructive operations
- **📊 Beautiful UI**: Premium Streamlit interface with modern design
- **🧠 Transparent Reasoning**: See how the AI thinks through each query
- **⚡ Fast Execution**: Optimized query execution with performance metrics

## 🏗️ Architecture

```mermaid
graph TD
    A[User Query] --> B[Streamlit Frontend]
    B --> C[FastAPI Backend]
    C --> D[LangGraph Agent]
    D --> E[Understand Query]
    E --> F[Retrieve Schema]
    F --> G[Generate SQL with Gemini]
    G --> H[Validate SQL]
    H --> I[Execute Query]
    I --> J[Return Results]
    J --> B
    
    K[Database] <--> C
```

## 📋 Prerequisites

- Python 3.9+
- Google Gemini API key ([Get one here](https://makersuite.google.com/app/apikey))
- A database to query (SQLite, PostgreSQL, or MySQL)

## 🚀 Quick Start

### 1. Clone and Install

```bash
cd text2sql
pip install -r requirements.txt
```

### 2. Set Up Environment

Create a `.env` file:

```bash
cp .env.example .env
```

Edit `.env` and add your Gemini API key:

```
GEMINI_API_KEY=your_api_key_here
BACKEND_URL=http://localhost:8000
```

### 3. Create Sample Database (Optional)

```bash
python sample_data/create_sample_db.py
```

This creates a `sample.db` SQLite database with sales data.

### 4. Start the Backend

```bash
uvicorn backend.app:app --reload
```

The API will be available at `http://localhost:8000`

### 5. Start the Frontend

In a new terminal:

```bash
streamlit run frontend/app.py
```

The UI will open in your browser at `http://localhost:8501`

## 💡 Usage

### Connecting to a Database

1. **SQLite**: `sqlite:///./sample.db`
2. **PostgreSQL**: `postgresql://user:password@localhost:5432/database`
3. **MySQL**: `mysql+pymysql://user:password@localhost:3306/database`

### Example Queries

Try these natural language questions:

- "Show me total sales by region"
- "What are the top 5 products by revenue?"
- "How many customers do we have in each region?"
- "List all sales from last month"
- "Which customer has the highest total purchase amount?"

## 🛠️ Technology Stack

- **Frontend**: Streamlit with custom CSS
- **Backend**: FastAPI
- **Agent Framework**: LangGraph
- **LLM**: Google Gemini (via LangChain)
- **Database**: SQLAlchemy (supports SQLite, PostgreSQL, MySQL)
- **Language**: Python 3.9+

## 📁 Project Structure

```
text2sql/
├── backend/
│   ├── app.py              # FastAPI application
│   ├── db_manager.py       # Database connection manager
│   ├── models.py           # Pydantic models
│   └── agent/
│       ├── state.py        # Agent state definition
│       ├── nodes.py        # Agent workflow nodes
│       ├── tools.py        # Database tools
│       └── graph.py        # LangGraph workflow
├── frontend/
│   └── app.py              # Streamlit application
├── sample_data/
│   └── create_sample_db.py # Sample database generator
├── requirements.txt
├── .env.example
└── README.md
```

## 🔒 Security Features

- **Read-Only Queries**: Only SELECT statements are allowed
- **SQL Injection Prevention**: Parameterized queries via SQLAlchemy
- **Query Timeout**: 5-second maximum execution time
- **Result Limiting**: Maximum 1000 rows per query

## 🧪 API Endpoints

- `POST /connect` - Connect to a database
- `GET /schema/{connection_id}` - Get database schema
- `POST /query` - Execute natural language query
- `GET /connections` - List active connections
- `DELETE /disconnect/{connection_id}` - Disconnect from database
- `GET /health` - Health check

## 🎨 UI Features

- **Modern Design**: Glassmorphism with gradient backgrounds
- **Responsive Layout**: Works on desktop and tablet
- **Real-time Status**: Connection status indicators
- **Schema Viewer**: Browse database tables and columns
- **Query History**: See reasoning steps for each query
- **Performance Metrics**: Execution time and row counts

## 🐛 Troubleshooting

### Backend won't start
- Check if port 8000 is available
- Verify `GEMINI_API_KEY` is set in `.env`
- Ensure all dependencies are installed

### Can't connect to database
- Verify connection string format
- Check database is running and accessible
- For PostgreSQL/MySQL, ensure drivers are installed

### Queries fail
- Check if database connection is active
- Verify table names in schema viewer
- Review reasoning steps for error details

## 📝 License

MIT License - feel free to use this project for learning and development!

## 🤝 Contributing

Contributions are welcome! Feel free to open issues or submit pull requests.

## 🙏 Acknowledgments

- Built with [LangGraph](https://github.com/langchain-ai/langgraph)
- Powered by [Google Gemini](https://deepmind.google/technologies/gemini/)
- UI framework: [Streamlit](https://streamlit.io/)

---

**Made with ❤️ using LangGraph and Google Gemini**
