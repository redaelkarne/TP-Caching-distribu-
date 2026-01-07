"""Create many sample products in the configured database using Faker."""
from faker import Faker
from app.db import init_db, get_session
from app.models import Product

def load_sample(n=10000, batch=1000):
    """Insert n fake products in batches for performance."""
    init_db()
    fake = Faker()
    created = 0
    with get_session() as session:
        for start in range(0, n, batch):
            batch_items = []
            end = min(n, start + batch)
            for i in range(start, end):
                name = fake.unique.company() + " " + fake.word()
                description = fake.sentence(nb_words=12)
                price = round(fake.pyfloat(left_digits=3, right_digits=2, positive=True, min_value=1, max_value=1000), 2)
                p = Product(name=name, description=description, price=price)
                batch_items.append(p)
            session.add_all(batch_items)
            session.commit()
            created += len(batch_items)
            print(f"Inserted {created}/{n}")

    print(f"Loaded {created} sample products")

if __name__ == "__main__":
    # default: insert 10k products
    load_sample(10000, batch=1000)
