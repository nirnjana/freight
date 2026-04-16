import os
from threading import Lock
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
import logging

logger = logging.getLogger(__name__)

Base = declarative_base()

class DatabaseSingleton:
    """
    Strict Singleton class to manage the SQLAlchemy Database Engine and SessionMaker.
    Ensures that only one connection pool exists per process.
    """
    _instance = None
    _lock = Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(DatabaseSingleton, cls).__new__(cls)
                cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        # We assume the docker-compose passes this DB URL.
        # Fallback to local SQLite if testing locally outside docker.
        self.database_url = os.getenv(
            "DATABASE_URL", 
            "sqlite:///./freightsentinel.db"
        )
        
        # Connect Args: check_same_thread is needed for SQLite, but ignores Postgres.
        connect_args = {"check_same_thread": False} if "sqlite" in self.database_url else {}
        
        # We create the engine once.
        logger.info(f"Initializing Database Engine: {self.database_url}")
        self.engine = create_engine(
            self.database_url, 
            connect_args=connect_args,
            pool_pre_ping=True  # Ensure connections are alive before using them
        )
        
        self.SessionLocal = sessionmaker(
            autocommit=False, 
            autoflush=False, 
            bind=self.engine
        )

    def get_db(self):
        """Generator to yield a database session."""
        db = self.SessionLocal()
        try:
            yield db
        finally:
            db.close()

# Export a single global instance
db_manager = DatabaseSingleton()
get_db = db_manager.get_db
