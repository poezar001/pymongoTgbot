
from dotenv import load_dotenv
from pymongo import MongoClient
import os



load_dotenv()

# Connect to MongoDB

mongo_uri = os.getenv("MONGO_URI")

# Connect to MongoDB Server

client = MongoClient(mongo_uri)

# Select database

db = client["mydatabase"]


def dbconnect():
    return db

