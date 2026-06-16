import sqlite3

conn = sqlite3.connect('database.db')
curr = conn.cursor()

# Delete the old table with the space typo
curr.execute("DROP TABLE IF EXISTS messages_new;")

# Create it cleanly with underscores
curr.execute("""
CREATE TABLE messages_new (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender_id INTEGER,
    recever_id INTEGER, 
    message TEXT,
    send_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
""")

conn.commit()
curr.close()
conn.close()
print("Table fixed successfully!")