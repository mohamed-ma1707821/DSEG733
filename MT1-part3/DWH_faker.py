import pandas as pd
import numpy as np
from faker import Faker
import random
from sqlalchemy import create_engine, text

# ==========================================
# 1. CONFIGURATION
# ==========================================
DB_CONNECTION_STR = "postgresql://postgres:xxxxxxxx@localhost:5432/cinema_dw"

# Constants
NUM_FACT_ROWS = 1000000
START_DATE = '2014-01-01'
END_DATE = '2026-12-31'

# Initialize tools
fake = Faker()
engine = create_engine(DB_CONNECTION_STR)

def generate_and_load_data():
    print("--- Starting Data Generation ---")

    # ==========================================
    # 2. GENERATE DIMENSIONS
    # ==========================================
    
    # --- A. DateDT ---
    print("Generating DateDT...")
    dates = pd.date_range(start=START_DATE, end=END_DATE)
    date_df = pd.DataFrame({
        'date_id': range(1, len(dates) + 1),
        'full_date': dates,
        'day_of_month': dates.day,
        'month_num': dates.month,
        'month_name': dates.strftime('%B'),
        'quarter_num': dates.quarter,
        'year': dates.year,
        'day_of_week': dates.dayofweek + 1, # 1=Monday, 7=Sunday
        'week_num': dates.isocalendar().week,
        'is_weekend': dates.dayofweek >= 5
    })

    # --- B. TimeDT ---
    # Generating one entry per minute to cover 24 hours
    print("Generating TimeDT...")
    times = pd.date_range("00:00", "23:59", freq="1min").time
    time_df = pd.DataFrame({
        'time_id': range(1, len(times) + 1),
        'full_time': times,
        'hour': [t.hour for t in times],
        'minute': [t.minute for t in times],
        'part_of_day': [
            'Night' if h < 6 else 
            'Morning' if h < 12 else 
            'Afternoon' if h < 18 else 'Evening' 
            for h in [t.hour for t in times]
        ]
    })

    # --- C. cinemaDT (with city) ---
    print("Generating cinemaDT...")
    cinema_df = pd.DataFrame([{
        'cinema_id': i,
        'address': fake.street_address(),
        'state': fake.state(),
        'city': fake.city() # Essential for Q11, Q13, Q15, Q18
    } for i in range(1, 51)])

    # --- D. Other Dimensions ---
    print("Generating other dimensions...")
    
    # CustomerDT
    customer_df = pd.DataFrame([{
        'customer_id': i,
        'name': fake.name(),
        'dateofbirth': fake.date_of_birth(minimum_age=10, maximum_age=90),
        'address': fake.address(),
        'gender': random.choice(['Male', 'Female'])
    } for i in range(1, 2001)])

    # movieDT
    genre_ids = list(range(1, 11)) # Assuming 10 genres
    movie_df = pd.DataFrame([{
        'movie_id': i,
        'title': fake.catch_phrase(),
        'release_date': fake.date_between(start_date='-10y', end_date='today'),
        'language': random.choice(['English', 'Spanish', 'French', 'Arabic']),
        'cost': round(random.uniform(1e6, 1e8), 2),
        'country': fake.country(),
        'genre_id': random.choice(genre_ids) 
    } for i in range(1, 501)])

    # genreDT
    genre_df = pd.DataFrame({
        'genre_id': genre_ids,
        'name': ['Action', 'Comedy', 'Drama', 'Horror', 'Sci-Fi', 'Romance', 'Documentary', 'Thriller', 'Animation', 'Adventure']
    })

    # hallDT
    hall_df = pd.DataFrame([{
        'hall_id': i,
        'capacity': random.choice([50, 100, 200, 400]),
        'size_category': random.choice(['Small', 'Medium', 'Large'])
    } for i in range(1, 101)])

    # promotionDT
    promotion_df = pd.DataFrame([{
        'promotion_id': i,
        'description': fake.bs(),
        'start_date': fake.date_this_decade(),
        'end_date': fake.date_this_decade(),
        'discount': round(random.uniform(0.05, 0.50), 2)
    } for i in range(1, 51)])

    # directorDT
    director_df = pd.DataFrame([{
        'director_id': i,
        'name': fake.name(),
        'dateofbirth': fake.date_of_birth(minimum_age=30, maximum_age=80),
        'gender': random.choice(['Male', 'Female'])
    } for i in range(1, 101)])

    # StarDT
    star_df = pd.DataFrame([{
        'star_id': i,
        'name': fake.name(),
        'dateofbirth': fake.date_of_birth(minimum_age=20, maximum_age=70),
        'gender': random.choice(['Male', 'Female'])
    } for i in range(1, 201)])

    # transactionChannelDT
    channel_df = pd.DataFrame([
        {'transaction_channel_id': 1, 'channel_name': 'Online', 'system': 'iOS', 'browser': 'Safari'},
        {'transaction_channel_id': 2, 'channel_name': 'Online', 'system': 'Android', 'browser': 'Chrome'},
        {'transaction_channel_id': 3, 'channel_name': 'Online', 'system': 'Windows', 'browser': 'Firefox'},
        {'transaction_channel_id': 4, 'channel_name': 'Offline', 'system': 'POS', 'browser': None}
    ])

    # paymentMethodDT
    payment_methods = {1: 'Credit Card', 2: 'Cash', 3: 'Debit Card', 4: 'Mobile Wallet'}
    payment_df = pd.DataFrame([
        {'payment_method_id': k, 'name': v} for k, v in payment_methods.items()
    ])

    # ==========================================
    # 3. GENERATE FACT TABLE (ticketFT)
    # ==========================================
    print(f"Generating {NUM_FACT_ROWS} rows for ticketFT (this may take a moment)...")

    # Helper for weighted random choice
    def random_ids(ids, n):
        return np.random.choice(ids, n)

    # Generate core columns
    ticket_data = {
        'ticket_id': np.arange(1, NUM_FACT_ROWS + 1),
        'row': np.random.choice(['A', 'B', 'C', 'D', 'E', 'F'], NUM_FACT_ROWS),
        'seat': np.random.randint(1, 30, NUM_FACT_ROWS),
        'price': np.round(np.random.uniform(10, 50, NUM_FACT_ROWS), 2),
        'transaction_id': np.random.randint(1, NUM_FACT_ROWS // 2, NUM_FACT_ROWS), # Group some tickets
        
        # Foreign Keys
        'transaction_date_id': random_ids(date_df['date_id'], NUM_FACT_ROWS),
        'transaction_time_id': random_ids(time_df['time_id'], NUM_FACT_ROWS),
        'show_date_id': random_ids(date_df['date_id'], NUM_FACT_ROWS), # Ideally >= txn date, simplified here
        'show_time_id': random_ids(time_df['time_id'], NUM_FACT_ROWS),
        'customer_id': random_ids(customer_df['customer_id'], NUM_FACT_ROWS),
        'movie_id': random_ids(movie_df['movie_id'], NUM_FACT_ROWS),
        'cinema_id': random_ids(cinema_df['cinema_id'], NUM_FACT_ROWS),
        'hall_id': random_ids(hall_df['hall_id'], NUM_FACT_ROWS),
        'promotion_id': random_ids(promotion_df['promotion_id'], NUM_FACT_ROWS), # Or use None/Null logic
        'transaction_channel_id': random_ids(channel_df['transaction_channel_id'], NUM_FACT_ROWS),
        'payment_method_id': random_ids(list(payment_methods.keys()), NUM_FACT_ROWS),
        'star_id': random_ids(star_df['star_id'], NUM_FACT_ROWS), # Matches 'FK start_id' in diagram concept
        'director_id': random_ids(director_df['director_id'], NUM_FACT_ROWS),
        'genre_id': random_ids(genre_df['genre_id'], NUM_FACT_ROWS),
        
        # Derived/Calculated
        'age_at_purchase': np.random.randint(15, 80, NUM_FACT_ROWS),
    }

    fact_df = pd.DataFrame(ticket_data)

    # Post-processing Logic
    # 1. net_sale_amount = price - random discount (simplified)
    fact_df['net_sale_amount'] = fact_df['price'] * np.random.uniform(0.8, 1.0, NUM_FACT_ROWS)
    fact_df['net_sale_amount'] = fact_df['net_sale_amount'].round(2)

    # 2. pay_method (redundant text column required by schema)
    # Map ID back to name
    fact_df['pay_method'] = fact_df['payment_method_id'].map(payment_methods)

    # 3. age_group
    # Simple binning logic
    bins = [0, 18, 30, 50, 100]
    labels = ['<18', '18-30', '31-50', '50+']
    fact_df['age_group'] = pd.cut(fact_df['age_at_purchase'], bins=bins, labels=labels)
    
    # 4. show_id (dummy operational ID)
    fact_df['show_id'] = np.random.randint(1000, 9999, NUM_FACT_ROWS)

    # ==========================================
    # 4. LOAD TO POSTGRES
    # ==========================================
    print("Loading data to PostgreSQL...")
    
    with engine.begin() as conn:
        # Clear existing data to avoid PK conflicts or orphans
        # Using CASCADE to handle any lingering constraints safely
        print("Truncating tables...")
        conn.execute(text("""
            TRUNCATE TABLE 
            ticketFT, DateDT, TimeDT, cinemaDT, hallDT, promotionDT, 
            movieDT, CustomerDT, genreDT, directorDT, StarDT, 
            transactionChannelDT, paymentMethodDT 
            CASCADE;
        """))

        # Load Dimensions
        print("Uploading dimensions...")
        date_df.to_sql('datedt', conn, if_exists='append', index=False)
        time_df.to_sql('timedt', conn, if_exists='append', index=False)
        cinema_df.to_sql('cinemadt', conn, if_exists='append', index=False)
        customer_df.to_sql('customerdt', conn, if_exists='append', index=False)
        movie_df.to_sql('moviedt', conn, if_exists='append', index=False)
        hall_df.to_sql('halldt', conn, if_exists='append', index=False)
        promotion_df.to_sql('promotiondt', conn, if_exists='append', index=False)
        director_df.to_sql('directordt', conn, if_exists='append', index=False)
        star_df.to_sql('stardt', conn, if_exists='append', index=False)
        genre_df.to_sql('genredt', conn, if_exists='append', index=False)
        channel_df.to_sql('transactionchanneldt', conn, if_exists='append', index=False)
        payment_df.to_sql('paymentmethoddt', conn, if_exists='append', index=False)

        # Load Fact Table
        print("Uploading Fact Table (chunked)...")
        # 'chunksize' is critical for large datasets to manage memory
        fact_df.to_sql('ticketft', conn, if_exists='append', index=False, chunksize=10000)

    print("SUCCESS: Database populated with synthetic data.")

if __name__ == "__main__":
    generate_and_load_data()
