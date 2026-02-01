"""
Sample Python file for testing the indexer.
"""

class UserAuthentication:
    """Handle user authentication and login."""
    
    def __init__(self, database):
        self.database = database
        self.session_manager = SessionManager()
    
    def login(self, username, password):
        """
        Authenticate user with username and password.
        
        Args:
            username: User's username
            password: User's password
            
        Returns:
            Session token if successful, None otherwise
        """
        user = self.database.find_user(username)
        
        if user and self.verify_password(user, password):
            token = self.session_manager.create_session(user)
            return token
        
        return None
    
    def verify_password(self, user, password):
        """Verify password hash."""
        import hashlib
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        return user.password_hash == password_hash
    
    def logout(self, token):
        """Logout user by invalidating session token."""
        self.session_manager.invalidate_session(token)


class SessionManager:
    """Manage user sessions."""
    
    def __init__(self):
        self.sessions = {}
    
    def create_session(self, user):
        """Create a new session for user."""
        import uuid
        token = str(uuid.uuid4())
        self.sessions[token] = {
            'user_id': user.id,
            'username': user.username,
            'created_at': self._get_timestamp()
        }
        return token
    
    def invalidate_session(self, token):
        """Remove a session."""
        if token in self.sessions:
            del self.sessions[token]
    
    def _get_timestamp(self):
        """Get current timestamp."""
        from datetime import datetime
        return datetime.now().isoformat()


def hash_password(password):
    """
    Hash a password for secure storage.
    
    Args:
        password: Plain text password
        
    Returns:
        Hashed password string
    """
    import hashlib
    return hashlib.sha256(password.encode()).hexdigest()
