"""
Runner script to create Pulse AI database collections.
Run with: python backend/migrations/006_run_migrations.py
"""
import sys
sys.path.insert(0, '/app/backend')

import asyncio
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
import os

from migrations.006_create_pulse_ai_collections import create_pulse_collections, migrate_existing_data

async def main():
    load_dotenv()
    mongo_url = os.environ['MONGO_URL']
    db_name = os.environ['DB_NAME']

    client = AsyncIOMotorClient(mongo_url)
    db = client[db_name]

    print("Creating Pulse AI collections...")
    await create_pulse_collections(db)
    await migrate_existing_data(db)

    client.close()
    print("Migration complete!")

if __name__ == "__main__":
    asyncio.run(main())