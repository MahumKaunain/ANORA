import sqlite3
conn = sqlite3.connect("community.db")
print(conn.execute("SELECT * FROM community_members").fetchall())