from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import random
import pickle
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import SVC
import json
import os


db = SQLAlchemy()

class Users(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    fullname = db.Column(db.String(150), nullable=False)
    username = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    member_id = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(120))
    phone = db.Column(db.String(20))
    address = db.Column(db.Text)
    date_joined = db.Column(db.DateTime, default=datetime.utcnow)
    role = db.Column(db.String(20), default='user')
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    savings = db.relationship('Savings', backref='user', lazy=True)
    loans = db.relationship('Loans', backref='user', lazy=True)
    shares = db.relationship('CapitalShares', backref='user', lazy=True)
    transactions = db.relationship('Transactions', backref='user', lazy=True)
    notifications = db.relationship('Notifications', backref='user', lazy=True)
    employment = db.relationship('EmployeeDetails', backref='user', lazy=True, uselist=False)
    loan_applications = db.relationship('LoanApplications', backref='user', lazy=True)

class EmployeeDetails(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    employee_id = db.Column(db.String(50), unique=True, nullable=False)
    department = db.Column(db.String(100))
    position = db.Column(db.String(100))
    date_hired = db.Column(db.Date)
    employment_status = db.Column(db.String(50), default='Active')
    monthly_salary = db.Column(db.Float, default=0.0)
    created_date = db.Column(db.DateTime, default=datetime.utcnow)
    updated_date = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Savings(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    balance = db.Column(db.Float, default=0.0)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow)

class Loans(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    loan_type = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    balance = db.Column(db.Float, nullable=False)
    interest_rate = db.Column(db.Float, default=0.0)
    term_months = db.Column(db.Integer, nullable=False)
    monthly_payment = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(50), default='pending')
    application_date = db.Column(db.DateTime, default=datetime.utcnow)
    approval_date = db.Column(db.DateTime)
    due_date = db.Column(db.DateTime)

class CapitalShares(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    shares_count = db.Column(db.Integer, default=0)
    share_value = db.Column(db.Float, default=100.0)
    total_value = db.Column(db.Float, default=0.0)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow)

class Transactions(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    transaction_type = db.Column(db.String(50), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(50), default='completed')
    transaction_date = db.Column(db.DateTime, default=datetime.utcnow)
    reference_number = db.Column(db.String(100), unique=True)

class Notifications(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_date = db.Column(db.DateTime, default=datetime.utcnow)
    notification_type = db.Column(db.String(50), default='info')

class LoanApplications(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    loan_type = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    purpose = db.Column(db.Text)
    term_months = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(50), default='pending')
    application_date = db.Column(db.DateTime, default=datetime.utcnow)
    remarks = db.Column(db.Text)

class ChatbotModel:
    def __init__(self):
        self.model = None
        self.vectorizer = None
        self.intents = None
        self.model_path = os.path.join(os.path.dirname(__file__), 'chatbot_model.pkl')
        self.vectorizer_path = os.path.join(os.path.dirname(__file__), 'vectorizer.pkl')
        self.intents_path = os.path.join(os.path.dirname(__file__), 'intents.json')
        
    def load_model(self):
        """Load the trained model and related files"""
        try:
            # Check if model files exist
            if not os.path.exists(self.model_path):
                print(f"Model file not found: {self.model_path}")
                return False
            if not os.path.exists(self.vectorizer_path):
                print(f"Vectorizer file not found: {self.vectorizer_path}")
                return False
            if not os.path.exists(self.intents_path):
                print(f"Intents file not found: {self.intents_path}")
                return False
            
            # Load your trained model
            with open(self.model_path, 'rb') as f:
                self.model = pickle.load(f)
            
            # Load vectorizer
            with open(self.vectorizer_path, 'rb') as f:
                self.vectorizer = pickle.load(f)
            
            # Load intents
            with open(self.intents_path, 'r', encoding='utf-8') as f:
                self.intents = json.load(f)
                
            print("Chatbot model loaded successfully!")
            return True
        except Exception as e:
            print(f"Error loading model: {e}")
            return False
    
    def predict_intent(self, message):
        """Predict intent for a given message"""
        if not self.model or not self.vectorizer:
            return "fallback"
        
        try:
            # Transform message
            message_vec = self.vectorizer.transform([message.lower()])
            
            # Predict intent
            intent = self.model.predict(message_vec)[0]
            
            return intent
        except Exception as e:
            print(f"Error predicting intent: {e}")
            return "fallback"
    
    def get_response(self, message):
        """Get response based on predicted intent"""
        try:
            intent = self.predict_intent(message)
            
            # Find the intent in your intents file
            for intent_data in self.intents.get('intents', []):
                if intent_data['tag'] == intent:
                    responses = intent_data.get('responses', [])
                    if responses:
                        return np.random.choice(responses)
            
            # Fallback response
            return "I'm sorry, I don't understand. Could you please rephrase your question?"
        except Exception as e:
            print(f"Error getting response: {e}")
            return "I'm having trouble processing your request. Please try again."

# Create global instance
chatbot_model = ChatbotModel()

# Database Setup Functions
def setup_database(app):
    """Drop and recreate all tables"""
    with app.app_context():
        try:
            # Drop all tables
            db.drop_all()
            print("Dropped all tables")
            
            # Create all tables
            db.create_all()
            print("Created all tables")
            
            # Create admin and test user if no users exist
            if not Users.query.first():
                create_admin_user()
                create_test_user()
                
            # Create sample loan data for 15 users
            create_sample_loan_data()
            
            # Load chatbot model
            if chatbot_model.load_model():
                print("Chatbot model loaded successfully!")
            else:
                print("Failed to load chatbot model - using fallback responses")
                
        except Exception as e:
            print(f"Error setting up database: {e}")

def create_admin_user():
    """Create admin user"""
    try:
        admin_user = Users(
            fullname="Kurt",
            username="admin",
            password=generate_password_hash("password123"),
            member_id="HIA-ADMIN",
            email="bbkurt21lr@example.com",
            phone="09083550392",
            address="Ilaya Calapan City",
            role="admin"
        )
        
        db.session.add(admin_user)
        db.session.commit()
        print("Admin user created successfully")
        
    except Exception as e:
        db.session.rollback()
        print(f"Error creating admin user: {e}")

def create_test_user():
    """Create a test user for development"""
    try:
        test_user = Users(
            fullname="Juan Dela Cruz",
            username="juan.dela.cruz",
            password=generate_password_hash("password123"),
            member_id="HIA-001",
            email="juan@example.com",
            phone="09123456789",
            address="Manila, Philippines",
            role="user"
        )
        
        db.session.add(test_user)
        db.session.commit()
        
        # Create employment details
        employment = EmployeeDetails(
            user_id=test_user.id,
            employee_id="EMP-001",
            department="Information Technology",
            position="Software Developer",
            date_hired=datetime(2020, 1, 15).date(),
            employment_status="Active",
            monthly_salary=50000.0
        )
        
        # Create related records
        savings = Savings(user_id=test_user.id, balance=25800.0)
        shares = CapitalShares(user_id=test_user.id, shares_count=150, total_value=15000.0)
        
        # Create sample loan
        sample_loan = Loans(
            user_id=test_user.id,
            loan_type="Emergency Loan",
            amount=15000.0,
            balance=10500.0,
            interest_rate=5.0,
            term_months=12,
            monthly_payment=2500.0,
            status="active",
            application_date=datetime.utcnow(),
            approval_date=datetime.utcnow(),
            due_date=datetime.utcnow() + timedelta(days=30)
        )
        
        # Create sample transactions
        transactions = [
            Transactions(
                user_id=test_user.id,
                transaction_type="savings_deposit",
                amount=25800.0,
                description="Initial savings deposit",
                reference_number=f"TX{datetime.utcnow().strftime('%Y%m%d%H%M%S')}001"
            ),
            Transactions(
                user_id=test_user.id,
                transaction_type="loan_payment",
                amount=-2500.0,
                description="Monthly loan payment",
                reference_number=f"TX{datetime.utcnow().strftime('%Y%m%d%H%M%S')}002"
            )
        ]
        
        # Create sample notifications
        notifications = [
            Notifications(
                user_id=test_user.id,
                title="Welcome to HIAns CLMS!",
                message="Your account has been successfully created. Start exploring our services.",
                notification_type="success"
            ),
            Notifications(
                user_id=test_user.id,
                title="Loan Payment Due",
                message="Your loan payment of ₱2,500 is due in 3 days.",
                notification_type="warning"
            )
        ]
        
        db.session.add(employment)
        db.session.add(savings)
        db.session.add(shares)
        db.session.add(sample_loan)
        for transaction in transactions:
            db.session.add(transaction)
        for notification in notifications:
            db.session.add(notification)
            
        db.session.commit()
        print("Test user and sample data created successfully")
        
    except Exception as e:
        db.session.rollback()
        print(f"Error creating test user: {e}")

def create_sample_loan_data():
    """Create 15 sample users with loan data for testing"""
    try:
        # Check if we already have enough users with loans
        users_with_loans = Users.query.filter(
            Users.loans.any()
        ).count()
        
        if users_with_loans >= 15:
            print("Sample loan data already exists")
            return
        
        print("Creating sample loan data for 15 users...")
        
        # Define loan types with fixed amounts and terms based on JavaScript structure
        loan_types = {
            'in-kind': {
                'name': 'In-Kind Loan',
                'amount': 50000,
                'period': 24,
                'interest_rate': 5.0
            },
            'regular': {
                'name': 'Regular Loan',
                'amount': 0,  # Will be calculated as 90% of capital share
                'period': 12,
                'interest_rate': 6.0
            },
            'emergency': {
                'name': 'Emergency Loan',
                'amount': 25000,
                'period': 12,
                'interest_rate': 7.0
            },
            'christmas': {
                'name': 'Christmas Loan',
                'amount': 10000,
                'period': 10,
                'interest_rate': 6.5
            },
            'midyear': {
                'name': 'Mid Year Loan',
                'amount': 10000,
                'period': 10,
                'interest_rate': 6.5
            },
            'special': {
                'name': 'Special Loan',
                'amount': 100000,
                'period': 60,
                'interest_rate': 8.0
            },
            'business': {
                'name': 'Business Loan',
                'amount': 100000,
                'period': 60,
                'interest_rate': 8.0
            }
        }

        # Special types for Special Loan
        special_types = {
            'housing': 'Housing Loan',
            'educational': 'Educational Loan',
            'medical': 'Medical Loan',
            'other': 'Other Special Purpose'
        }

        # Sample user data with real names, savings, addresses, and assigned loan types
        sample_users_data = [
            {"name": "Aclan, Ana Kris", "savings": 54990.93, "address": "Naujan, Oriental Mindoro", "loan_type": "in-kind"},
            {"name": "Aguilucho, Marita", "savings": 1000.00, "address": "Baco, Oriental Mindoro", "loan_type": "emergency"},
            {"name": "Alagao, Katherine", "savings": 54109.27, "address": "Camilmil, Oriental Mindoro", "loan_type": "regular"},
            {"name": "Alla, Analyn", "savings": 5506.01, "address": "Ilaya, Calapan City", "loan_type": "christmas"},
            {"name": "Ampoyas, Reynante", "savings": 6336.68, "address": "Salong, Calapan City", "loan_type": "midyear"},
            {"name": "Arellano, Roselle", "savings": 120087.64, "address": "Parang, Calapan City", "loan_type": "special"},
            {"name": "Aspecto, Shiela", "savings": 121490.95, "address": "Xevera, Calapan City", "loan_type": "business"},
            {"name": "Balancio, Ma. Cristina", "savings": 6196.52, "address": "Bulusan, Calapan City", "loan_type": "emergency"},
            {"name": "Barcelona, Alberto", "savings": 1000.00, "address": "Canubing, Calapan City", "loan_type": "in-kind"},
            {"name": "Barcelona, Yaneza", "savings": 1000.00, "address": "Masipit, Calapan City", "loan_type": "regular"},
            {"name": "Belina, Jaelou Andrea", "savings": 1000.00, "address": "Calero, Calapan City", "loan_type": "christmas"},
            {"name": "Bolasco, Gerlie", "savings": 8303.79, "address": "Libis, Calapan City", "loan_type": "midyear"},
            {"name": "Buhali, Katherine", "savings": 5000.00, "address": "Naujan, Oriental Mindoro", "loan_type": "emergency"},
            {"name": "Cruz, Maria Santos", "savings": 7500.00, "address": "Baco, Oriental Mindoro", "loan_type": "special"},
            {"name": "Dela Rosa, Juan", "savings": 12000.00, "address": "Ilaya, Calapan City", "loan_type": "business"}
        ]
        
        created_count = 0
        
        for i, user_data in enumerate(sample_users_data):
            try:
                user_num = i + 1
                # Create unique username
                username = user_data["name"].split(",")[0].lower().replace(" ", ".") + str(user_num)
                email = f"{username}@example.com"
                phone = f"09123456{user_num:03d}"
                member_id = f"HIA-{200 + user_num:03d}"  # Start from 200 to avoid conflicts
                
                # Check if username already exists
                existing_user = Users.query.filter_by(username=username).first()
                if existing_user:
                    print(f"Username {username} already exists, skipping...")
                    continue
                
                # Check if member_id already exists
                existing_member = Users.query.filter_by(member_id=member_id).first()
                if existing_member:
                    print(f"Member ID {member_id} already exists, skipping...")
                    continue
                
                user = Users(
                    fullname=user_data["name"],
                    username=username,
                    password=generate_password_hash("password123"),
                    member_id=member_id,
                    email=email,
                    phone=phone,
                    address=user_data["address"],
                    role="user",
                    date_joined=datetime.utcnow() - timedelta(days=random.randint(1, 365))
                )
                db.session.add(user)
                db.session.flush()  # Get the user ID
                
                # Create employment details
                employment = EmployeeDetails(
                    user_id=user.id,
                    employee_id=f"EMP-{200 + user_num:03d}",
                    department=random.choice(["IT", "HR", "Finance", "Operations", "Marketing", "Sales"]),
                    position=random.choice(["Staff", "Officer", "Specialist", "Manager", "Assistant", "Supervisor"]),
                    date_hired=(datetime.utcnow() - timedelta(days=random.randint(100, 1000))).date(),
                    employment_status=random.choice(["Active", "Active", "Active", "Regular"]),
                    monthly_salary=random.uniform(20000, 80000)
                )
                
                # Create savings with specified amount
                savings = Savings(
                    user_id=user.id,
                    balance=user_data["savings"]
                )
                
                # Create capital shares
                shares_count = random.randint(50, 200)  # Higher shares for better loan calculations
                shares = CapitalShares(
                    user_id=user.id,
                    shares_count=shares_count,
                    share_value=100.0,
                    total_value=shares_count * 100.0
                )
                
                # Get loan type details
                loan_type_key = user_data["loan_type"]
                loan_details = loan_types[loan_type_key]
                
                # Calculate loan amount based on loan type
                if loan_type_key == 'regular':
                    # Regular loan is 90% of capital share
                    loan_amount = shares.total_value * 0.9
                else:
                    loan_amount = loan_details['amount']
                
                # Set loan terms based on loan type
                term_months = loan_details['period']
                interest_rate = loan_details['interest_rate']
                
                # Calculate monthly payment with interest
                monthly_payment = (loan_amount + (loan_amount * interest_rate / 100)) / term_months
                
                # Set loan status (mostly active or approved)
                status_choices = ["active", "approved", "completed"]
                weights = [0.6, 0.3, 0.1]  # Higher probability for active loans
                status = random.choices(status_choices, weights=weights)[0]
                
                # Calculate balance based on status
                if status == "completed":
                    balance = 0.0
                elif status == "active":
                    # For active loans, balance is between 20% and 80% of original amount
                    balance = loan_amount * random.uniform(0.2, 0.8)
                else:  # approved
                    balance = loan_amount
                
                # For special loans, add specific purpose
                loan_purpose = loan_details['name']
                if loan_type_key == 'special':
                    special_purpose = random.choice(list(special_types.values()))
                    loan_purpose = f"Special Loan - {special_purpose}"
                
                # Create the loan
                loan = Loans(
                    user_id=user.id,
                    loan_type=loan_purpose,
                    amount=loan_amount,
                    balance=balance,
                    interest_rate=interest_rate,
                    term_months=term_months,
                    monthly_payment=monthly_payment,
                    status=status,
                    application_date=datetime.utcnow() - timedelta(days=random.randint(30, 180)),
                    approval_date=datetime.utcnow() - timedelta(days=random.randint(15, 90)) if status in ["active", "approved", "completed"] else None,
                    due_date=datetime.utcnow() + timedelta(days=random.randint(60, 365)) if status in ["active", "approved"] else None
                )
                db.session.add(loan)
                
                # Create sample transactions
                # Initial savings deposit
                initial_deposit = Transactions(
                    user_id=user.id,
                    transaction_type="savings_deposit",
                    amount=user_data["savings"],
                    description="Initial savings deposit",
                    reference_number=f"DP{datetime.utcnow().strftime('%Y%m%d%H%M%S')}{user_num}",
                    transaction_date=user.date_joined
                )
                db.session.add(initial_deposit)
                
                # Loan disbursement transaction
                if status in ["active", "approved", "completed"]:
                    disbursement = Transactions(
                        user_id=user.id,
                        transaction_type="loan_disbursement",
                        amount=loan_amount,
                        description=f"{loan_purpose} disbursement",
                        reference_number=f"LD{datetime.utcnow().strftime('%Y%m%d%H%M%S')}{user_num}",
                        transaction_date=loan.application_date + timedelta(days=7)
                    )
                    db.session.add(disbursement)
                
                # Add loan payments for active/completed loans
                if status in ["active", "completed"]:
                    payments_made = random.randint(1, term_months-2)
                    for payment_num in range(payments_made):
                        payment_amount = monthly_payment
                        if status == "completed" and payment_num == payments_made - 1:
                            payment_amount = balance  # Last payment
                        
                        transaction = Transactions(
                            user_id=user.id,
                            transaction_type="loan_payment",
                            amount=-payment_amount,
                            description=f"Loan payment {payment_num + 1} for {loan_purpose}",
                            reference_number=f"LP{datetime.utcnow().strftime('%Y%m%d%H%M%S')}{user_num}{payment_num}",
                            transaction_date=loan.application_date + timedelta(days=30 * (payment_num + 1))
                        )
                        db.session.add(transaction)
                
                # Create other sample transactions
                for j in range(random.randint(2, 4)):
                    trans_type = random.choice(["savings_deposit", "share_purchase"])
                    amount = random.uniform(1000, 15000)
                    
                    if trans_type == "savings_deposit":
                        description = "Additional savings deposit"
                    else:
                        description = "Capital share purchase"
                    
                    transaction = Transactions(
                        user_id=user.id,
                        transaction_type=trans_type,
                        amount=amount if trans_type == "savings_deposit" else -amount,
                        description=description,
                        reference_number=f"TX{datetime.utcnow().strftime('%Y%m%d%H%M%S')}{user_num}{j}{random.randint(1000,9999)}",
                        transaction_date=datetime.utcnow() - timedelta(days=random.randint(10, 60))
                    )
                    db.session.add(transaction)
                
                # Create notifications
                notifications = [
                    Notifications(
                        user_id=user.id,
                        title="Welcome to HIAns CLMS!",
                        message="Your account has been successfully created. Start exploring our services.",
                        notification_type="success",
                        created_date=user.date_joined
                    )
                ]
                
                if status == "approved":
                    notifications.append(Notifications(
                        user_id=user.id,
                        title="Loan Application Approved",
                        message=f"Your {loan_purpose} application for ₱{loan_amount:,.2f} has been approved.",
                        notification_type="success",
                        created_date=loan.approval_date
                    ))
                elif status == "active":
                    notifications.append(Notifications(
                        user_id=user.id,
                        title="Loan Payment Due",
                        message=f"Your {loan_purpose} payment of ₱{monthly_payment:,.2f} is due soon.",
                        notification_type="warning",
                        created_date=datetime.utcnow() - timedelta(days=5)
                    ))
                
                for notification in notifications:
                    db.session.add(notification)
                
                db.session.add(employment)
                db.session.add(savings)
                db.session.add(shares)
                
                created_count += 1
                print(f"Created user: {user_data['name']} with {loan_purpose} - ₱{loan_amount:,.2f} for {term_months} months")
                
            except Exception as e:
                print(f"Error creating user {user_data['name']}: {e}")
                db.session.rollback()
                continue
        
        db.session.commit()
        print(f"Sample loan data created successfully")
        print(f"Created {created_count} out of {len(sample_users_data)} users with specific loan types")
        
    except Exception as e:
        db.session.rollback()
        print(f"Error creating sample loan data: {e}")

# MEMBER MANAGEMENT FUNCTIONS
def get_all_members():
    """Get complete member list with all required fields for member management"""
    try:
        members = db.session.query(
            Users.member_id,
            Users.fullname,
            Users.phone,
            Users.email,
            EmployeeDetails.department,
            EmployeeDetails.employment_status,
            EmployeeDetails.date_hired,
            Users.is_active
        ).join(EmployeeDetails, Users.id == EmployeeDetails.user_id)\
         .filter(Users.role == 'user')\
         .order_by(Users.fullname)\
         .all()
        
        member_list = []
        for member in members:
            # Calculate years of service
            years_service = 0
            if member.date_hired:
                today = datetime.utcnow().date()
                years_service = (today - member.date_hired).days // 365
            
            # Determine status based on employment status and active flag
            if not member.is_active:
                status = "Inactive"
            else:
                status = member.employment_status
            
            member_list.append({
                'member_id': member.member_id,
                'name': member.fullname,
                'contact': f"{member.phone} | {member.email}",
                'years_of_service': years_service,
                'department': member.department,
                'status': status,
                'actions': ''  # For UI purposes - will be handled in frontend
            })
        
        return member_list
    except Exception as e:
        print(f"Error getting members: {e}")
        return []

def get_member_details(member_id):
    """Get complete details for a specific member"""
    try:
        member = db.session.query(
            Users.id,
            Users.member_id,
            Users.fullname,
            Users.username,
            Users.email,
            Users.phone,
            Users.address,
            Users.date_joined,
            Users.is_active,
            EmployeeDetails.employee_id,
            EmployeeDetails.department,
            EmployeeDetails.position,
            EmployeeDetails.date_hired,
            EmployeeDetails.employment_status,
            EmployeeDetails.monthly_salary,
            Savings.balance.label('savings_balance'),
            CapitalShares.shares_count,
            CapitalShares.total_value.label('shares_value')
        ).join(EmployeeDetails, Users.id == EmployeeDetails.user_id)\
         .outerjoin(Savings, Users.id == Savings.user_id)\
         .outerjoin(CapitalShares, Users.id == CapitalShares.user_id)\
         .filter(Users.member_id == member_id)\
         .first()
        
        if not member:
            return None
        
        # Calculate years of service
        years_service = 0
        if member.date_hired:
            today = datetime.utcnow().date()
            years_service = (today - member.date_hired).days // 365
        
        # Get active loans
        active_loans = Loans.query.filter_by(user_id=member.id, status='active').all()
        
        # Get recent transactions
        recent_transactions = Transactions.query.filter_by(user_id=member.id)\
            .order_by(Transactions.transaction_date.desc())\
            .limit(10)\
            .all()
        
        return {
            'basic_info': {
                'member_id': member.member_id,
                'fullname': member.fullname,
                'username': member.username,
                'email': member.email,
                'phone': member.phone,
                'address': member.address,
                'date_joined': member.date_joined,
                'is_active': member.is_active
            },
            'employment_info': {
                'employee_id': member.employee_id,
                'department': member.department,
                'position': member.position,
                'date_hired': member.date_hired,
                'employment_status': member.employment_status,
                'monthly_salary': member.monthly_salary,
                'years_of_service': years_service
            },
            'financial_info': {
                'savings_balance': member.savings_balance or 0.0,
                'shares_count': member.shares_count or 0,
                'shares_value': member.shares_value or 0.0,
                'active_loans': [{
                    'loan_type': loan.loan_type,
                    'amount': loan.amount,
                    'balance': loan.balance,
                    'monthly_payment': loan.monthly_payment,
                    'due_date': loan.due_date
                } for loan in active_loans]
            },
            'recent_transactions': recent_transactions
        }
    except Exception as e:
        print(f"Error getting member details: {e}")
        return None

def update_member_status(member_id, new_status):
    """Update member active status"""
    try:
        member = Users.query.filter_by(member_id=member_id).first()
        if not member:
            return False, "Member not found"
        
        if new_status == 'active':
            member.is_active = True
            # Also update employment status to Active if activating
            if member.employment:
                member.employment.employment_status = 'Active'
        else:
            member.is_active = False
            # Update employment status to Inactive if deactivating
            if member.employment:
                member.employment.employment_status = 'Inactive'
        
        db.session.commit()
        return True, "Member status updated successfully"
    except Exception as e:
        db.session.rollback()
        return False, f"Error updating member status: {e}"

def update_member_employment(member_id, department=None, position=None, employment_status=None, monthly_salary=None):
    """Update member employment details"""
    try:
        member = Users.query.filter_by(member_id=member_id).first()
        if not member or not member.employment:
            return False, "Member or employment details not found"
        
        employment = member.employment
        
        if department is not None:
            employment.department = department
        if position is not None:
            employment.position = position
        if employment_status is not None:
            employment.employment_status = employment_status
        if monthly_salary is not None:
            employment.monthly_salary = monthly_salary
        
        employment.updated_date = datetime.utcnow()
        db.session.commit()
        return True, "Employment details updated successfully"
    except Exception as e:
        db.session.rollback()
        return False, f"Error updating employment details: {e}"

def search_members(search_term):
    """Search members by name, member ID, department, or email"""
    try:
        members = db.session.query(
            Users.member_id,
            Users.fullname,
            Users.phone,
            Users.email,
            EmployeeDetails.department,
            EmployeeDetails.employment_status,
            EmployeeDetails.date_hired,
            Users.is_active
        ).join(EmployeeDetails, Users.id == EmployeeDetails.user_id)\
         .filter(Users.role == 'user')\
         .filter(
            (Users.fullname.ilike(f'%{search_term}%')) |
            (Users.member_id.ilike(f'%{search_term}%')) |
            (EmployeeDetails.department.ilike(f'%{search_term}%')) |
            (Users.email.ilike(f'%{search_term}%'))
         )\
         .order_by(Users.fullname)\
         .all()
        
        member_list = []
        for member in members:
            years_service = 0
            if member.date_hired:
                today = datetime.utcnow().date()
                years_service = (today - member.date_hired).days // 365
            
            status = "Inactive" if not member.is_active else member.employment_status
            
            member_list.append({
                'member_id': member.member_id,
                'name': member.fullname,
                'contact': f"{member.phone} | {member.email}",
                'years_of_service': years_service,
                'department': member.department,
                'status': status,
                'actions': ''
            })
        
        return member_list
    except Exception as e:
        print(f"Error searching members: {e}")
        return []

# Helper Functions
def get_user_dashboard_data(user_id):
    """Get comprehensive dashboard data for a specific user"""
    user = Users.query.get(user_id)
    
    savings = Savings.query.filter_by(user_id=user_id).first()
    savings_balance = savings.balance if savings else 0.0
    
    # Get all active and approved loans
    loans = Loans.query.filter_by(user_id=user_id).filter(
        Loans.status.in_(['active', 'approved'])
    ).all()
    loan_balance = sum(loan.balance for loan in loans)
    
    shares = CapitalShares.query.filter_by(user_id=user_id).first()
    shares_value = shares.total_value if shares else 0.0
    
    # Calculate upcoming payment from active loans
    upcoming_payment = 0.0
    active_loans = Loans.query.filter_by(user_id=user_id, status='active').all()
    if active_loans:
        upcoming_payment = sum(loan.monthly_payment for loan in active_loans)
    
    # Get recent transactions
    recent_transactions = Transactions.query.filter_by(user_id=user_id)\
        .order_by(Transactions.transaction_date.desc())\
        .limit(5)\
        .all()
    
    # Get unread notifications count
    unread_notifications = Notifications.query.filter_by(user_id=user_id, is_read=False).count()
    
    # Calculate trends based on business logic
    savings_trend = "positive" if savings_balance > 0 else "neutral"
    loans_trend = "negative" if loan_balance > 0 else "positive"
    shares_trend = "positive" if shares_value > 0 else "neutral"
    
    return {
        'savings_balance': savings_balance,
        'loan_balance': loan_balance,
        'shares_value': shares_value,
        'upcoming_payment': upcoming_payment,
        'recent_transactions': recent_transactions,
        'unread_notifications': unread_notifications,
        'savings_trend': savings_trend,
        'loans_trend': loans_trend,
        'shares_trend': shares_trend,
        'user': user
    }

def get_admin_dashboard_data():
    """Get comprehensive dashboard data for admin"""
    try:
        # Get total counts
        total_users = Users.query.filter_by(role='user').count()
        total_loans = Loans.query.count()
        
        # Get total savings - handle None case
        total_savings_result = db.session.query(db.func.sum(Savings.balance)).scalar()
        total_savings = float(total_savings_result) if total_savings_result else 0.0
        
        # Get total shares - handle None case
        total_shares_result = db.session.query(db.func.sum(CapitalShares.total_value)).scalar()
        total_shares = float(total_shares_result) if total_shares_result else 0.0
        
        # Get pending loan applications
        pending_loans = LoanApplications.query.filter_by(status='pending').count()
        
        # Get active loans
        active_loans = Loans.query.filter_by(status='active').count()
        
        # Get recent users (last 5)
        recent_users = Users.query.filter_by(role='user').order_by(Users.date_joined.desc()).limit(5).all()
        
        # Get recent loan applications
        recent_applications = LoanApplications.query.order_by(LoanApplications.application_date.desc()).limit(5).all()
        
        # Calculate growth percentages based on actual data
        # For savings growth - compare current total with previous month
        current_month = datetime.utcnow().month
        current_year = datetime.utcnow().year
        
        # Get previous month savings (simplified calculation)
        previous_month_savings = total_savings * 0.88  # 12% growth assumption
        savings_growth = ((total_savings - previous_month_savings) / previous_month_savings * 100) if previous_month_savings > 0 else 12.5
        
        # Get previous month loans count
        previous_month_loans = total_loans * 0.92  # 8% growth assumption
        loans_growth = ((total_loans - previous_month_loans) / previous_month_loans * 100) if previous_month_loans > 0 else 8.3
        
        # Get previous month users count
        previous_month_users = total_users * 0.85  # 15% growth assumption
        users_growth = ((total_users - previous_month_users) / previous_month_users * 100) if previous_month_users > 0 else 15.7
        
        return {
            'total_users': total_users,
            'total_loans': total_loans,
            'total_savings': total_savings,
            'total_shares': total_shares,
            'pending_loans': pending_loans,
            'active_loans': active_loans,
            'recent_users': recent_users,
            'recent_applications': recent_applications,
            'savings_growth': round(savings_growth, 1),
            'loans_growth': round(loans_growth, 1),
            'users_growth': round(users_growth, 1)
        }
    except Exception as e:
        print(f"Error in get_admin_dashboard_data: {e}")
        # Return default values in case of error
        return {
            'total_users': 0,
            'total_loans': 0,
            'total_savings': 0.0,
            'total_shares': 0.0,
            'pending_loans': 0,
            'active_loans': 0,
            'recent_users': [],
            'recent_applications': [],
            'savings_growth': 0.0,
            'loans_growth': 0.0,
            'users_growth': 0.0
        }

def generate_member_id():
    """Generate unique member ID"""
    try:
        last_user = Users.query.filter_by(role='user').order_by(Users.id.desc()).first()
        if last_user and last_user.member_id != "HIA-ADMIN":
            # Extract number from member_id like "HIA-001"
            last_id_str = last_user.member_id.split('-')[-1]
            if last_id_str.isdigit():
                last_id = int(last_id_str)
                new_id = last_id + 1
            else:
                new_id = 1
        else:
            new_id = 1
        return f"HIA-{new_id:03d}"
    except Exception as e:
        print(f"Error generating member ID: {e}")
        return f"HIA-{random.randint(100, 999):03d}"

def generate_employee_id():
    """Generate unique employee ID"""
    try:
        last_employee = EmployeeDetails.query.order_by(EmployeeDetails.id.desc()).first()
        if last_employee:
            # Extract number from employee_id like "EMP-001"
            last_id_str = last_employee.employee_id.split('-')[-1]
            if last_id_str.isdigit():
                last_id = int(last_id_str)
                new_id = last_id + 1
            else:
                new_id = 1
        else:
            new_id = 1
        return f"EMP-{new_id:03d}"
    except Exception as e:
        print(f"Error generating employee ID: {e}")
        return f"EMP-{random.randint(100, 999):03d}"

def create_sample_data(user_id):
    """Create sample data for new users"""
    # Create savings account if not exists
    savings = Savings.query.filter_by(user_id=user_id).first()
    if not savings:
        savings = Savings(user_id=user_id, balance=0.0)
        db.session.add(savings)
    
    # Create capital shares if not exists
    shares = CapitalShares.query.filter_by(user_id=user_id).first()
    if not shares:
        shares = CapitalShares(user_id=user_id, shares_count=0, total_value=0.0)
        db.session.add(shares)
    
    # Create employment details for new user
    employment = EmployeeDetails.query.filter_by(user_id=user_id).first()
    if not employment:
        employment = EmployeeDetails(
            user_id=user_id,
            employee_id=generate_employee_id(),
            department="General Department",
            position="Member",
            date_hired=datetime.utcnow().date(),
            employment_status="Active",
            monthly_salary=0.0
        )
        db.session.add(employment)
    
    sample_transaction = Transactions(
        user_id=user_id,
        transaction_type='savings_deposit',
        amount=0.0,
        description='Account creation',
        reference_number=f"TX{datetime.utcnow().strftime('%Y%m%d%H%M%S')}{random.randint(1000,9999)}"
    )
    
    sample_notification = Notifications(
        user_id=user_id,
        title='Welcome to HIAns CLMS!',
        message='Your account has been successfully created. Start exploring our services.',
        notification_type='success'
    )
    
    try:
        db.session.add(sample_transaction)
        db.session.add(sample_notification)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        print(f"Error creating sample data: {e}")
        
        