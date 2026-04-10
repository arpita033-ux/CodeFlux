#!/bin/bash
set -e

echo "Starting Sentinel X Omega Backend..."

# Create necessary directories if they don't exist
mkdir -p /app/database
mkdir -p /app/models
mkdir -p /app/logs
mkdir -p /app/temp

# Set permissions
chmod -R 755 /app/database
chmod -R 755 /app/models
chmod -R 755 /app/logs
chmod -R 755 /app/temp

# Check if database exists, if not create it
if [ ! -f "/app/database/sentinel_x_omega.db" ]; then
    echo "Creating SQLite database..."
    touch /app/database/sentinel_x_omega.db
fi

# Wait for any dependent services (if needed)
# sleep 5

# Run database migrations if needed
echo "Initializing database..."
cd /app
python -c "
import sys
import os
sys.path.insert(0, '/app')
os.environ['DATABASE_PATH'] = '/app/database/sentinel_x_omega.db'
try:
    from backend.app.services.database_service import DatabaseService
    import asyncio
    async def init():
        db = DatabaseService()
        await db.initialize()
        await db.close()
    asyncio.run(init())
    print('Database initialized successfully')
except Exception as e:
    print(f'Database initialization warning: {e}')
    print('Continuing startup...')
"

echo "Starting FastAPI server..."
exec python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --log-level info
