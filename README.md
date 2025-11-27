# LLM Instructions Manager

A user-friendly Streamlit application for managing PostgreSQL `assistant_instructions` table with comprehensive logging, undo functionality, and robust error handling.

## Features

✨ **Key Features:**
- 🔍 **View & Edit**: Browse and modify existing instructions in a clean, tabular interface
- ➕ **Add New**: Create new instruction records with validation
- � **Active State**: Toggle instructions as active/inactive
- �🔙 **Undo Changes**: Revert any change using the comprehensive log system
- 📊 **Change History**: View complete audit trail with filtering options
- 📝 **Detailed Logging**: All changes are logged with timestamps and before/after states
- 🐛 **Debug Tools**: Built-in tools for diagnosing database locks and connection issues
- 🎨 **Modern UI**: Beautiful, responsive interface with custom styling

## Installation

### Prerequisites
- Python 3.8 or higher
- PostgreSQL database
- pip package manager

### Setup Steps

1. **Clone or navigate to the project directory:**
```bash
cd d:\llm_instructions
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Configure Environment:**
   - Create a `.env` file in the root directory (copy from `.env.example`)
   - Add your database credentials:
   ```env
   DB_HOST=your_host
   DB_PORT=5432
   DB_NAME=your_db
   DB_USER=your_user
   DB_PASSWORD=your_password
   ```

## Usage

### Starting the Application

Run the Streamlit app:
```bash
streamlit run app.py
```

The application will open in your default web browser at `http://localhost:8501`.

### Connecting to Database

1. The application automatically connects using credentials from your `.env` file.
2. Connection status is displayed in the sidebar.
3. The app will automatically create the `assistant_instructions` table if it doesn't exist.

### Managing Instructions

#### View & Edit Tab
- View all instructions in a table format
- Select an instruction by ID to edit
- Modify **Assistant Name**, **Assistant Instruction**, or toggle **Active** state
- Click "Save Changes" to update (automatically logged)

#### Add New Tab
- Fill in the form with instruction details
- **Assistant Name** and **Assistant Instruction** are required
- **Active** defaults to True
- Click "Add Instruction" to create (automatically logged)

#### Undo Changes Tab
- View the 10 most recent changes
- Each change shows:
  - Timestamp
  - Operation type (INSERT, UPDATE, DELETE)
  - Record ID
  - Before and after states
- Click "Undo This Change" to revert any operation

#### Change History Tab
- View complete audit trail
- Filter by:
  - Operation type
  - Date
- Download history as CSV

## Database Schema

The application uses the following table structure:

```sql
CREATE TABLE assistant_instructions (
    id SERIAL PRIMARY KEY,
    assistant_name VARCHAR(255) NOT NULL,
    assistant_instruction TEXT NOT NULL,
    active_state BOOLEAN DEFAULT TRUE,
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    modified_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**Note**: The `modified_date` is automatically updated via a database trigger.

## Logging System

The application uses a dual logging system:

1. **Application Logs** (`app.log`):
   - Tracks application events, errors, and debugging info
   - Rotated automatically (max 10MB, 5 backups)
   - Useful for troubleshooting connection issues

2. **Change Logs** (`instruction_changes.log`):
   - Tracks data modifications in JSON format
   - Used for the "Undo" and "History" features

### Change Log Format

```json
{
  "timestamp": "2025-11-27 15:08:42",
  "operation": "UPDATE",
  "record_id": 1,
  "old_data": {
    "id": 1,
    "assistant_name": "Old Name",
    "assistant_instruction": "Old instruction",
    "active_state": true,
    "created_date": "...",
    "modified_date": "..."
  },
  "new_data": {
    "id": 1,
    "assistant_name": "New Name",
    "assistant_instruction": "New instruction",
    "active_state": false,
    "created_date": "...",
    "modified_date": "..."
  }
}
```

## File Structure

```
d:\llm_instructions\
├── app.py                      # Main Streamlit application
├── database.py                 # Database manager class
├── logger.py                   # Change logger class
├── config.py                   # Configuration management
├── requirements.txt            # Python dependencies
├── .env                        # Environment variables (credentials)
├── .env.example                # Example environment file
├── debug_locks.py              # Tool to clear database locks
├── migrate_schema.py           # Schema migration utility
├── app.log                     # Application logs
└── instruction_changes.log     # Data change logs
```

## Troubleshooting

### Connection Issues
- Check `app.log` for detailed error messages.
- Verify `.env` file contains correct credentials.
- Ensure PostgreSQL is running and accessible.

### Database Locks (App Hanging)
If the application hangs at "Verifying table schema...", it might be due to a database lock.
Run the debug tool to identify and kill blocking processes:

```bash
python debug_locks.py
```

### Schema Migration
If you have an old version of the table, use the migration script to update it safely:

```bash
python migrate_schema.py
```

## Advanced Usage

### Programmatic Access

You can use the database and logger classes independently:

```python
from database import DatabaseManager
from logger import ChangeLogger
from config import DB_CONFIG

# Initialize
db = DatabaseManager(**DB_CONFIG)
logger = ChangeLogger()

# Add instruction
new_id = db.add_instruction(
    assistant_name="Customer Support",
    assistant_instruction="Be helpful...",
    active_state=True
)

# Log the change
logger.log_change(
    operation="INSERT",
    record_id=new_id,
    old_data=None,
    new_data={...}
)
```

## Security Notes

⚠️ **Important Security Considerations:**

1. **Never commit `.env`** to version control (it's in `.gitignore`).
2. Use environment variables for production deployments.
3. Ensure your PostgreSQL user has appropriate permissions.
4. The log files may contain sensitive data - protect them accordingly.
