import psycopg2
from psycopg2 import sql, extras
from typing import List, Dict, Optional
from datetime import datetime
import logging
import time

logger = logging.getLogger(__name__)

class DatabaseManager:
    """Manages PostgreSQL database operations for assistant_instructions table"""
    
    def __init__(self, host: str, port: str, database: str, user: str, password: str):
        """
        Initialize database connection
        
        Args:
            host: Database host
            port: Database port
            database: Database name
            user: Database user
            password: Database password
        """
        self.connection_params = {
            'host': host,
            'port': port,
            'database': database,
            'user': user,
            'password': password
        }
        self.conn = None
        self.connect()
        self.ensure_table_exists()
    
    def connect(self):
        """Establish database connection"""
        try:
            logger.info(f"Connecting to database {self.connection_params['database']} at {self.connection_params['host']}")
            self.conn = psycopg2.connect(**self.connection_params)
            self.conn.autocommit = False
            logger.info("Database connection established successfully")
        except psycopg2.Error as e:
            logger.error(f"Failed to connect to database: {str(e)}", exc_info=True)
            raise Exception(f"Failed to connect to database: {str(e)}")
    
    def ensure_connection(self):
        """Ensure database connection is active"""
        if self.conn is None or self.conn.closed:
            logger.warning("Database connection lost. Reconnecting...")
            self.connect()
    
    def ensure_table_exists(self):
        """Create assistant_instructions table if it doesn't exist"""
        self.ensure_connection()
        
        create_table_query = """
        CREATE TABLE IF NOT EXISTS assistant_instructions (
            id SERIAL PRIMARY KEY,
            assistant_name VARCHAR(255) NOT NULL,
            assistant_instruction TEXT NOT NULL,
            active_state BOOLEAN DEFAULT TRUE,
            created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            modified_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE OR REPLACE FUNCTION update_modified_date_column()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.modified_date = CURRENT_TIMESTAMP;
            RETURN NEW;
        END;
        $$ language 'plpgsql';
        
        DROP TRIGGER IF EXISTS update_assistant_instructions_modified_date ON assistant_instructions;
        
        CREATE TRIGGER update_assistant_instructions_modified_date
        BEFORE UPDATE ON assistant_instructions
        FOR EACH ROW
        EXECUTE FUNCTION update_modified_date_column();
        """
        
        try:
            logger.info("Verifying table schema...")
            with self.conn.cursor() as cursor:
                # Check if table exists first to avoid unnecessary locking
                cursor.execute("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = 'assistant_instructions'
                    );
                """)
                table_exists = cursor.fetchone()[0]
                
                if table_exists:
                    logger.debug("Table already exists. Skipping creation.")
                else:
                    logger.info("Table does not exist. Creating...")
                    cursor.execute(create_table_query)
                    self.conn.commit()
                    logger.info("Table created successfully")
                    
        except psycopg2.Error as e:
            self.conn.rollback()
            logger.error(f"Failed to create table: {str(e)}", exc_info=True)
            raise Exception(f"Failed to create table: {str(e)}")
    
    def get_all_instructions(self) -> List[Dict]:
        """
        Retrieve all instructions from the database
        
        Returns:
            List of dictionaries containing instruction data
        """
        self.ensure_connection()
        
        query = """
        SELECT id, assistant_name, assistant_instruction, active_state,
               created_date, modified_date
        FROM assistant_instructions
        ORDER BY id;
        """
        
        try:
            start_time = time.time()
            with self.conn.cursor(cursor_factory=extras.RealDictCursor) as cursor:
                cursor.execute(query)
                results = cursor.fetchall()
                
                logger.info(f"Retrieved {len(results)} instructions in {time.time() - start_time:.4f}s")
                
                # Convert to list of dicts and handle datetime serialization
                return [
                    {
                        'id': row['id'],
                        'assistant_name': row['assistant_name'],
                        'assistant_instruction': row['assistant_instruction'],
                        'active_state': row['active_state'],
                        'created_date': row['created_date'].isoformat() if row['created_date'] else None,
                        'modified_date': row['modified_date'].isoformat() if row['modified_date'] else None
                    }
                    for row in results
                ]
        except psycopg2.Error as e:
            logger.error(f"Failed to retrieve instructions: {str(e)}", exc_info=True)
            raise Exception(f"Failed to retrieve instructions: {str(e)}")
    
    def get_instruction_by_id(self, instruction_id: int) -> Optional[Dict]:
        """
        Retrieve a specific instruction by ID
        
        Args:
            instruction_id: ID of the instruction to retrieve
            
        Returns:
            Dictionary containing instruction data or None if not found
        """
        self.ensure_connection()
        
        query = """
        SELECT id, assistant_name, assistant_instruction, active_state,
               created_date, modified_date
        FROM assistant_instructions
        WHERE id = %s;
        """
        
        try:
            with self.conn.cursor(cursor_factory=extras.RealDictCursor) as cursor:
                cursor.execute(query, (instruction_id,))
                row = cursor.fetchone()
                
                if row:
                    return {
                        'id': row['id'],
                        'assistant_name': row['assistant_name'],
                        'assistant_instruction': row['assistant_instruction'],
                        'active_state': row['active_state'],
                        'created_date': row['created_date'].isoformat() if row['created_date'] else None,
                        'modified_date': row['modified_date'].isoformat() if row['modified_date'] else None
                    }
                return None
        except psycopg2.Error as e:
            logger.error(f"Failed to retrieve instruction {instruction_id}: {str(e)}", exc_info=True)
            raise Exception(f"Failed to retrieve instruction: {str(e)}")
    
    def add_instruction(self, assistant_name: str, assistant_instruction: str, 
                       active_state: bool = True) -> int:
        """
        Add a new instruction to the database
        
        Args:
            assistant_name: Name of the assistant
            assistant_instruction: The actual instruction text
            active_state: Whether the instruction is active (default: True)
            
        Returns:
            ID of the newly created instruction
        """
        # Input validation
        if not assistant_name or not assistant_name.strip():
            raise ValueError("Assistant name cannot be empty")
        if len(assistant_name) > 255:
            raise ValueError("Assistant name too long (max 255 characters)")
        if not assistant_instruction or not assistant_instruction.strip():
            raise ValueError("Instruction cannot be empty")

        self.ensure_connection()
        
        query = """
        INSERT INTO assistant_instructions (assistant_name, assistant_instruction, active_state)
        VALUES (%s, %s, %s)
        RETURNING id;
        """
        
        try:
            with self.conn.cursor() as cursor:
                cursor.execute(query, (assistant_name, assistant_instruction, active_state))
                new_id = cursor.fetchone()[0]
                self.conn.commit()
                logger.info(f"Added new instruction with ID {new_id}")
                return new_id
        except psycopg2.Error as e:
            self.conn.rollback()
            logger.error(f"Failed to add instruction: {str(e)}", exc_info=True)
            raise Exception(f"Failed to add instruction: {str(e)}")
    
    def update_instruction(self, instruction_id: int, assistant_name: str = None, 
                          assistant_instruction: str = None, active_state: bool = None):
        """
        Update an existing instruction
        
        Args:
            instruction_id: ID of the instruction to update
            assistant_name: New assistant name (optional)
            assistant_instruction: New instruction text (optional)
            active_state: New active state (optional)
        """
        # Input validation
        if assistant_name is not None:
            if not assistant_name.strip():
                raise ValueError("Assistant name cannot be empty")
            if len(assistant_name) > 255:
                raise ValueError("Assistant name too long (max 255 characters)")
        
        if assistant_instruction is not None and not assistant_instruction.strip():
            raise ValueError("Instruction cannot be empty")

        self.ensure_connection()
        
        # Build dynamic update query based on provided parameters
        update_fields = []
        params = []
        
        if assistant_name is not None:
            update_fields.append("assistant_name = %s")
            params.append(assistant_name)
        
        if assistant_instruction is not None:
            update_fields.append("assistant_instruction = %s")
            params.append(assistant_instruction)
        
        if active_state is not None:
            update_fields.append("active_state = %s")
            params.append(active_state)
        
        if not update_fields:
            return  # Nothing to update
        
        params.append(instruction_id)
        
        query = f"""
        UPDATE assistant_instructions
        SET {', '.join(update_fields)}
        WHERE id = %s;
        """
        
        try:
            with self.conn.cursor() as cursor:
                cursor.execute(query, params)
                self.conn.commit()
                logger.info(f"Updated instruction {instruction_id}")
        except psycopg2.Error as e:
            self.conn.rollback()
            logger.error(f"Failed to update instruction {instruction_id}: {str(e)}", exc_info=True)
            raise Exception(f"Failed to update instruction: {str(e)}")
    
    def delete_instruction(self, instruction_id: int):
        """
        Delete an instruction from the database
        
        Args:
            instruction_id: ID of the instruction to delete
        """
        self.ensure_connection()
        
        query = "DELETE FROM assistant_instructions WHERE id = %s;"
        
        try:
            with self.conn.cursor() as cursor:
                cursor.execute(query, (instruction_id,))
                self.conn.commit()
                logger.info(f"Deleted instruction {instruction_id}")
        except psycopg2.Error as e:
            self.conn.rollback()
            logger.error(f"Failed to delete instruction {instruction_id}: {str(e)}", exc_info=True)
            raise Exception(f"Failed to delete instruction: {str(e)}")
    
    def close(self):
        """Close database connection"""
        if self.conn and not self.conn.closed:
            self.conn.close()
            logger.info("Database connection closed")
    
    def __del__(self):
        """Cleanup on object destruction"""
        self.close()
