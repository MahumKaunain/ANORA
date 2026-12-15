import sqlite3

def update_community_vaniyambadi():
    conn = sqlite3.connect("community.db")
    cursor = conn.cursor()

    # Clear old test data if you want a fresh start, otherwise comment this out
    cursor.execute("DELETE FROM community_members")

    # Coordinates near Priyadarshini Engineering College (PEC), Vaniyambadi
    # PEC Location: ~12.6841, 78.6253
    helpers = [
        # Rank 1: Right at the College Gate
        ('Muskan', '9677788595', 12.6845, 78.6255, 'PEC Campus'),
        
        # Rank 2: Near Vaniyambadi Railway Station (~3km away)
        ('Mahum', '8925186593', 12.6880, 78.6120, 'Vaniyambadi Station'),
        
        # Rank 3: Near New Town (~4km away)
        ('Helper Tamil', '9000011111', 12.6750, 78.6300, 'New Town'),
        
        # Rank 4: Near Ambur (Too far - will be ignored by Hybrid logic)
        ('Helper Ambur', '9222233333', 12.7800, 78.7000, 'Ambur Bypass')
    ]

    cursor.executemany("""
    INSERT INTO community_members (name, phone, latitude, longitude, area) 
    VALUES (?, ?, ?, ?, ?)
    """, helpers)

    conn.commit()
    conn.close()
    print("✅ Community Database updated with Vaniyambadi Helpers!")

if __name__ == "__main__":
    update_community_vaniyambadi()