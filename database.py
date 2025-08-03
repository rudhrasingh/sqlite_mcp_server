import aiosqlite
import random
import argparse
import os
from pathlib import Path
import asyncio

def args_parser():
    parser = argparse.ArgumentParser(description='Initialize SQLite database with sample data')
    parser.add_argument('--db-path', default='company.db',
                      help='Path to the SQLite database file (default: company.db)')
    parser.add_argument('--employee-count', type=int, default=100,
                      help='Number of employees to generate (default: 100)')
    parser.add_argument('--force', action='store_true',
                      help='Override existing database if it exists')
    args = parser.parse_args()
    return args

def generate_department_name(index: int) -> str:
    """Generate department names for more than 20 departments"""
    base_departments = [
        "Engineering", "Human Resources", "Finance", "Marketing", "Sales",
        "Research & Development", "Customer Support", "Operations", "Legal",
        "Product Management", "Quality Assurance", "Business Development",
        "Public Relations", "Information Technology", "Administration",
        "Supply Chain", "Training", "Security", "Data Analytics", "Design"
    ]
    
    if index < len(base_departments):
        return base_departments[index]
    
    divisions = ["North", "South", "East", "West", "Global", "Regional", "International"]
    numbers = ["I", "II", "III", "IV", "V"]
    
    dept = random.choice(base_departments)
    division = random.choice(divisions)
    number = random.choice(numbers)
    
    return f"{division} {dept} {number}"

args = args_parser()
DB_FILE = args.db_path

# Sample data for generating realistic records
FIRST_NAMES = ["James", "Mary", "John", "Patricia", "Robert", "Jennifer", "Michael", "Linda", "William", "Elizabeth", 
               "David", "Barbara", "Richard", "Susan", "Joseph", "Jessica", "Thomas", "Sarah", "Charles", "Karen",
               "Daniel", "Lisa", "Matthew", "Nancy", "Anthony", "Betty", "Donald", "Sandra", "Mark", "Margaret"]

LAST_NAMES = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez",
              "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin",
              "Lee", "Perez", "Thompson", "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson"]

DEPARTMENT_NAMES = [
    "Engineering", "Human Resources", "Finance", "Marketing", "Sales",
    "Research & Development", "Customer Support", "Operations", "Legal",
    "Product Management", "Quality Assurance", "Business Development",
    "Public Relations", "Information Technology", "Administration",
    "Supply Chain", "Training", "Security", "Data Analytics", "Design"
]

async def init_db():
    # Check if database already exists
    if os.path.exists(DB_FILE):
        if args.force:
            print(f"Database {DB_FILE} exists. Removing it due to --force flag...")
            os.remove(DB_FILE)
        else:
            print(f"Database {DB_FILE} already exists. Skipping initialization. Use --force to override.")
            return

    # Ensure the database directory exists
    Path(DB_FILE).parent.mkdir(parents=True, exist_ok=True)
    print(f"Creating new database: {DB_FILE}")
    
    async with aiosqlite.connect(DB_FILE) as db:
        # Create departments table
        await db.execute("""
            CREATE TABLE departments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                location TEXT NOT NULL,
                budget DECIMAL(15,2),
                manager_id INTEGER
            )
        """)
        
        # Create employees table
        await db.execute("""
            CREATE TABLE employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                department_id INTEGER,
                salary DECIMAL(10,2) NOT NULL,
                hire_date TEXT NOT NULL,
                date_of_birth TEXT NOT NULL,
                FOREIGN KEY (department_id) REFERENCES departments (id)
            )
        """)

        # Insert department records
        print("Generating 20 departments...")
        departments = []
        locations = ["Floor 1", "Floor 2", "Floor 3", "Floor 4", "Remote", 
                    "HQ", "Branch Office", "Satellite Office", "Regional HQ", "Virtual"]
        
        for i in range(20):
            name = generate_department_name(i)
            budget = random.randint(100000, 2000000)
            location = random.choice(locations)
            departments.append((name, location, budget))
        
        await db.executemany(
            "INSERT INTO departments (name, location, budget) VALUES (?, ?, ?)",
            departments
        )

        # Get department IDs for reference
        cursor = await db.execute("SELECT id FROM departments")
        department_ids = [row[0] for row in await cursor.fetchall()]

        # Insert employee records
        employee_count = args.employee_count
        print(f"Generating {employee_count} employees...")
        batch_size = 100  # Insert in batches to avoid memory issues
        used_emails = set()  # Keep track of used emails
        
        for batch in range(0, employee_count, batch_size):
            employees = []
            for i in range(batch_size):
                first_name = random.choice(FIRST_NAMES)
                last_name = random.choice(LAST_NAMES)
                
                # Generate a unique email
                while True:
                    # Use batch number and counter to ensure uniqueness
                    unique_id = f"{batch + i:04d}"
                    email = f"{first_name.lower()}.{last_name.lower()}.{unique_id}@company.com"
                    if email not in used_emails:
                        used_emails.add(email)
                        break
                
                department_id = random.choice(department_ids)
                salary = random.randint(50000, 200000)
                # Generate a random hire date between 2020 and 2025
                hire_year = random.randint(2020, 2025)
                hire_month = random.randint(1, 12)
                hire_day = random.randint(1, 28)
                hire_date = f"{hire_year}-{hire_month:02d}-{hire_day:02d}"

                # Generate a random date of birth between 1960 and 2000
                dob_year = random.randint(1960, 2000)
                dob_month = random.randint(1, 12)
                dob_day = random.randint(1, 28)
                date_of_birth = f"{dob_year}-{dob_month:02d}-{dob_day:02d}"

                employees.append((
                    first_name, last_name, email, department_id,
                    salary, hire_date, date_of_birth
                ))

            await db.executemany("""
                INSERT INTO employees 
                (first_name, last_name, email, department_id, salary, hire_date, date_of_birth)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, employees)

        print("Setting department managers...")
        # Update departments with random manager_ids
        cursor = await db.execute("SELECT id FROM employees")
        employee_ids = [row[0] for row in await cursor.fetchall()]
        
        for dept_id in department_ids:
            manager_id = random.choice(employee_ids)
            await db.execute(
                "UPDATE departments SET manager_id = ? WHERE id = ?",
                (manager_id, dept_id)
            )

        await db.commit()
        print("Database initialization completed successfully!")

async def get_db():
    """Get a database connection with row factory enabled"""
    db = await aiosqlite.connect(DB_FILE)
    db.row_factory = aiosqlite.Row
    return db



if __name__ == "__main__":
    asyncio.run(init_db())
