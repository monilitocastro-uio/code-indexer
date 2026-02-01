"""
Database connection and query utilities.
"""

class DatabaseConnection:
    """Manage database connections."""
    
    def __init__(self, host, port, database, username, password):
        self.host = host
        self.port = port
        self.database = database
        self.username = username
        self.password = password
        self.connection = None
    
    def connect(self):
        """Establish database connection."""
        try:
            # Simulated connection logic
            print(f"Connecting to {self.host}:{self.port}/{self.database}")
            self.connection = self._create_connection()
            return True
        except Exception as e:
            print(f"Connection failed: {e}")
            return False
    
    def _create_connection(self):
        """Create the actual database connection."""
        # This would use a real database driver
        return {"connected": True, "host": self.host}
    
    def disconnect(self):
        """Close database connection."""
        if self.connection:
            self.connection = None
            print("Database disconnected")
    
    def execute_query(self, query, params=None):
        """
        Execute a database query.
        
        Args:
            query: SQL query string
            params: Query parameters
            
        Returns:
            Query results
        """
        if not self.connection:
            raise RuntimeError("Not connected to database")
        
        print(f"Executing: {query}")
        # Simulated query execution
        return []


class QueryBuilder:
    """Build SQL queries programmatically."""
    
    def __init__(self, table):
        self.table = table
        self.wheres = []
        self.selects = ['*']
        self.limit_value = None
    
    def select(self, *columns):
        """Specify columns to select."""
        self.selects = list(columns)
        return self
    
    def where(self, condition):
        """Add WHERE clause."""
        self.wheres.append(condition)
        return self
    
    def limit(self, n):
        """Add LIMIT clause."""
        self.limit_value = n
        return self
    
    def build(self):
        """Build the final SQL query."""
        query = f"SELECT {', '.join(self.selects)} FROM {self.table}"
        
        if self.wheres:
            query += " WHERE " + " AND ".join(self.wheres)
        
        if self.limit_value:
            query += f" LIMIT {self.limit_value}"
        
        return query
