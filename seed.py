"""Seed demo data: python seed.py"""
from config import DB_PATH
from utils.seed_data import DEMO_USERS, seed_demo_data

if __name__ == "__main__":
    seed_demo_data(DB_PATH)
    print("Demo data seeded into", DB_PATH)
    for u in DEMO_USERS:
        print(f"  {u['email']} / {u['password']}  ({u['name']})")
