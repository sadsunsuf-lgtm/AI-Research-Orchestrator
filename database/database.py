from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from contextlib import contextmanager
import os
from typing import Generator

print("🔧 Setting up database...")

# Always use SQLite (simpler for development)
DATABASE_URL = "sqlite:///./ai_research.db"
print(f"📊 Using database: {DATABASE_URL}")

# Create SQLite engine
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
    echo=True  # Set to True to see SQL queries
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()

@contextmanager
def get_db() -> Generator[Session, None, None]:
    """
    Database session context manager.
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

def init_db():
    """Initialize database (create tables) WITHOUT importing models"""
    print("📋 Creating database tables...")
    
    # Define table creation SQL commands
    tables_sql = [
        # Users table
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT,
            is_active BOOLEAN DEFAULT 1,
            is_superuser BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """,
        
        # Research projects table
        """
        CREATE TABLE IF NOT EXISTS research_projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'pending',
            user_id INTEGER,
            parameters TEXT,
            results TEXT,
            metadata TEXT,
            progress REAL DEFAULT 0.0,
            duration_seconds REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
        """,
        
        # Research documents table
        """
        CREATE TABLE IF NOT EXISTS research_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER,
            title TEXT,
            content TEXT,
            document_type TEXT,
            format TEXT,
            file_path TEXT,
            metadata TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (project_id) REFERENCES research_projects (id)
        )
        """,
        
        # Agent logs table
        """
        CREATE TABLE IF NOT EXISTS agent_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER,
            agent_name TEXT,
            agent_type TEXT,
            action TEXT,
            input_data TEXT,
            output_data TEXT,
            duration REAL,
            status TEXT,
            error_message TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (project_id) REFERENCES research_projects (id)
        )
        """,
        
        # System config table
        """
        CREATE TABLE IF NOT EXISTS system_configs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key TEXT UNIQUE NOT NULL,
            value TEXT,
            value_type TEXT,
            category TEXT,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    ]
    
    # Execute each SQL command using text() for proper execution
    with engine.connect() as conn:
        for sql in tables_sql:
            conn.execute(text(sql))
        conn.commit()
    
    print("✅ Basic database tables created")
    
    # Try to create admin user
    try:
        # Check if we have passlib installed
        from passlib.context import CryptContext
        pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        
        with engine.connect() as conn:
            # Check if admin exists
            result = conn.execute(
                text("SELECT id FROM users WHERE email = :email"),
                {"email": "admin@airesearch.com"}
            ).fetchone()
            
            if not result:
                # Create admin user
                hashed_password = pwd_context.hash("admin123")
                conn.execute(
                    text("""
                    INSERT INTO users (email, password_hash, full_name, is_superuser) 
                    VALUES (:email, :password, :name, :superuser)
                    """),
                    {
                        "email": "admin@airesearch.com",
                        "password": hashed_password,
                        "name": "System Administrator",
                        "superuser": 1
                    }
                )
                conn.commit()
                print("✅ Admin user created: admin@airesearch.com / admin123")
            else:
                print("✅ Admin user already exists")
                
    except ImportError:
        print("⚠️ Passlib not installed, skipping admin user creation")
        print("💡 Run: pip install passlib[bcrypt]")
    except Exception as e:
        print(f"⚠️ Could not create admin user: {e}")

if __name__ == "__main__":
    print("\n" + "="*50)
    print("🧪 Database Setup")
    print("="*50)
    
    try:
        init_db()
        
        # Test connection
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1 as test")).fetchone()
            print(f"✅ Connection test: {result[0]}")
        
        print("\n🎉 Database setup completed successfully!")
        print(f"📊 Database file: {os.path.abspath('ai_research.db')}")
        
        # Show tables created
        with engine.connect() as conn:
            tables = conn.execute(text("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name NOT LIKE 'sqlite_%'
            """)).fetchall()
            
            if tables:
                print("\n📋 Tables created:")
                for table in tables:
                    print(f"   • {table[0]}")
            else:
                print("\n⚠️ No tables found")
        
    except Exception as e:
        print(f"\n❌ Database setup failed: {e}")
        import traceback
        traceback.print_exc()
        print("\n💡 Try installing dependencies:")
        print("pip install sqlalchemy passlib[bcrypt]")