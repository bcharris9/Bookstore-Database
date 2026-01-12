import os
import pymysql
from faker import Faker
import random
import bcrypt

# ----------------------------
#  Database Configuration
# ----------------------------
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_USER = os.getenv("DB_USER", "root")
DB_PASS = os.getenv("DB_PASS", "Fritz0420!")
DB_NAME = os.getenv("DB_NAME", "PROJECT")

fake = Faker()

def connect():
    return pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASS,
        database=DB_NAME,
        cursorclass=pymysql.cursors.DictCursor
    )


# ----------------------------
# FAST random password
# ----------------------------

# ----------------------------
# Batch Insert Users
# ----------------------------
def insert_users(count=100000, batch_size=10):
    db = connect()

    with db.cursor() as cur:
        for batch_start in range(0, count, batch_size):

            users_batch = []
            for i in range(batch_size):

                base_username = fake.user_name()
                unique_username = f"{base_username}_{batch_start+i}"  # guaranteed unique

                email = f"{unique_username}@example.com"
                hashed_password = bcrypt.hashpw(b"password123", bcrypt.gensalt(rounds=4)).decode("utf-8")


                users_batch.append((unique_username, email, hashed_password, 0))

            cur.executemany("""
                INSERT INTO Users (username, email, password_hash, is_manager)
                VALUES (%s, %s, %s, %s)
            """, users_batch)

            db.commit()
            print(f"Inserted {batch_start + batch_size} / {count} users")

    print(f"Inserted total: {count} users.")



# ----------------------------
# Batch Insert Books
# ----------------------------
def insert_books(count=1000000, batch_size=5000):
    db = connect()

    with db.cursor() as cur:
        for batch_start in range(0, count, batch_size):
            books_batch = []

            for _ in range(batch_size):
                title = fake.sentence(nb_words=4).replace('.', '')
                author = fake.name()
                price_buy = round(random.uniform(5, 50), 2)
                price_rent = round(price_buy * random.uniform(0.2, 0.5), 2)
                qty = random.randint(5, 50)

                books_batch.append((title, author, price_buy, price_rent, qty))

            cur.executemany("""
                INSERT INTO Books (book_title, author, price_buy, price_rent, quantity_available)
                VALUES (%s, %s, %s, %s, %s)
            """, books_batch)

            db.commit()
            print(f"Inserted {batch_start + batch_size} / {count} books")

    print(f"Inserted total: {count} books.")



def insert_admin():
    db = connect()

    with db.cursor() as cur:
        users_batch = []
        username = "admin"
        email = "bcharris9@tamu.edu"
        password = "admin"
        hashed_password = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

        users_batch.append((username, email, hashed_password, 1))

        cur.executemany("""
                INSERT INTO Users (username, email, password_hash, is_manager)
                VALUES (%s, %s, %s, %s)
            """, users_batch)

        db.commit()
        print(f"Inserted Admin User.")

# ----------------------------
# MAIN
# ----------------------------
if __name__ == "__main__":
    print("FAST Seeding database with test data...\n")

    insert_admin()
    insert_users(100000, 5000)    
    insert_books(1000000, 5000)

    print("\nDone!")
