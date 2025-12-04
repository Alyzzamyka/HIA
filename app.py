from flask import Flask, jsonify, session, request
from models import db, setup_database, Users, EmployeeDetails, Savings, CapitalShares, Transactions, Notifications, Loans, LoanApplications 
from routes import init_routes
from auth import admin_required
from werkzeug.security import generate_password_hash
from datetime import datetime
from models import generate_member_id, generate_employee_id 

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret123'
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/sirred_clms'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize database
db.init_app(app)

# Initialize all routes (including chatbot)
init_routes(app)

# TEMPORARY: Add API routes directly to app.py to test
@app.route('/api/test')
def test_api():
    return jsonify({"message": "API is working", "status": "success"})

@app.route('/api/members/test')
def test_members_api():
    return jsonify({"members": [], "test": "success"})

@app.route('/api/members')
@admin_required
def api_members():
    """API endpoint to get all members"""
    try:
        print("DIRECT API: /api/members endpoint called")
        
        members = Users.query.filter_by(role='user').all()
        print(f"DIRECT API: Found {len(members)} members")
        
        members_data = []
        for member in members:
            employment = EmployeeDetails.query.filter_by(user_id=member.id).first()
            
            members_data.append({
                "id": member.id,
                "member_id": member.member_id,
                "fullname": member.fullname,
                "email": member.email,
                "phone": member.phone,
                "department": employment.department if employment else "N/A",
                "position": employment.position if employment else "N/A",
                "date_hired": employment.date_hired.isoformat() if employment and employment.date_hired else None,
                "employment_status": employment.employment_status if employment else "N/A"
            })
        
        return jsonify(members_data)
        
    except Exception as e:
        print(f"Error in direct members API: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

# ADD THIS MISSING ROUTE:
@app.route('/api/members/add', methods=['POST'])
@admin_required
def api_add_member():
    """API endpoint to add new member"""
    try:
        print("DIRECT API: /api/members/add endpoint called")
        
        # Check if request is JSON
        if not request.is_json:
            return jsonify({
                "success": False,
                "error": "Content-Type must be application/json"
            }), 400
        
        data = request.get_json()
        print(f"DIRECT API: Received data: {data}")
        
        # Validate required fields
        required_fields = ['fullname', 'username', 'password', 'email', 'phone', 'department', 'position', 'date_hired']
        missing_fields = [field for field in required_fields if not data.get(field)]
        
        if missing_fields:
            return jsonify({
                "success": False,
                "error": f"Missing required fields: {', '.join(missing_fields)}"
            }), 400
        
        # Check if username already exists
        existing_user = Users.query.filter_by(username=data['username']).first()
        if existing_user:
            return jsonify({
                "success": False,
                "error": "Username already exists"
            }), 400
        
        # Check if email already exists
        existing_email = Users.query.filter_by(email=data['email']).first()
        if existing_email:
            return jsonify({
                "success": False,
                "error": "Email already exists"
            }), 400
        
        # Generate member ID
        member_id = generate_member_id()
        print(f"Generated member ID: {member_id}")
        
        # Create new user
        new_user = Users(
            fullname=data['fullname'],
            username=data['username'],
            password=generate_password_hash(data['password']),
            member_id=member_id,
            email=data['email'],
            phone=data['phone'],
            address=data.get('address', ''),
            role='user',
            date_joined=datetime.utcnow()
        )
        
        db.session.add(new_user)
        db.session.flush()  # Get the user ID
        
        print(f"Created user with ID: {new_user.id}")
        
        # Create employment details
        employment = EmployeeDetails(
            user_id=new_user.id,
            employee_id=generate_employee_id(),
            department=data['department'],
            position=data['position'],
            date_hired=datetime.strptime(data['date_hired'], '%Y-%m-%d').date(),
            employment_status='Active',
            monthly_salary=data.get('monthly_salary', 0.0)
        )
        
        # Create savings account with initial deposit
        initial_deposit = data.get('initial_deposit', 0.0)
        savings = Savings(
            user_id=new_user.id,
            balance=float(initial_deposit)
        )
        
        # Create capital shares
        shares = CapitalShares(
            user_id=new_user.id,
            shares_count=0,
            share_value=100.0,
            total_value=0.0
        )
        
        # Create initial transaction if there's an initial deposit
        if initial_deposit > 0:
            transaction = Transactions(
                user_id=new_user.id,
                transaction_type="savings_deposit",
                amount=float(initial_deposit),
                description="Initial savings deposit",
                reference_number=f"DP{datetime.utcnow().strftime('%Y%m%d%H%M%S')}{new_user.id}",
                transaction_date=datetime.utcnow()
            )
            db.session.add(transaction)
        
        # Create welcome notification
        notification = Notifications(
            user_id=new_user.id,
            title="Welcome to HIAns CLMS!",
            message="Your account has been successfully created. Start exploring our services.",
            notification_type="success"
        )
        
        db.session.add(employment)
        db.session.add(savings)
        db.session.add(shares)
        db.session.add(notification)
        db.session.commit()
        
        print("Member created successfully")
        
        return jsonify({
            "success": True,
            "message": "Member created successfully",
            "member_id": member_id,
            "user_id": new_user.id
        })
        
    except Exception as e:
        db.session.rollback()
        print(f"Error adding member: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

# LOANS API ROUTES - ALL IN ONE PLACE
@app.route('/api/loans')
@admin_required
def api_loans():
    """API endpoint to get all loans from BOTH tables (Loans and LoanApplications)"""
    try:
        print("API: /api/loans endpoint called - Getting data from BOTH tables")
        
        # Get loans from Loans table (approved, active, completed, rejected loans)
        loans_from_loans = db.session.query(
            Loans, Users
        ).join(
            Users, Loans.user_id == Users.id
        ).order_by(
            Loans.application_date.desc()
        ).all()
        
        # Get pending applications from LoanApplications table
        loans_from_applications = db.session.query(
            LoanApplications, Users
        ).join(
            Users, LoanApplications.user_id == Users.id
        ).filter(
            LoanApplications.status == 'pending'
        ).order_by(
            LoanApplications.application_date.desc()
        ).all()
        
        print(f"Found {len(loans_from_loans)} loans from Loans table")
        print(f"Found {len(loans_from_applications)} pending applications from LoanApplications table")
        
        loans_list = []
        
        # Process loans from Loans table
        for loan, user in loans_from_loans:
            loan_info = {
                "id": loan.id,
                "loan_id": f"LOAN-{loan.id:04d}",
                "member_id": user.member_id,
                "member_name": user.fullname,
                "loan_type": loan.loan_type,
                "amount": float(loan.amount),
                "balance": float(loan.balance),
                "interest_rate": float(loan.interest_rate),
                "term_months": loan.term_months,
                "monthly_payment": float(loan.monthly_payment),
                "status": loan.status,
                "application_date": loan.application_date.isoformat() if loan.application_date else None,
                "source": "loans_table"
            }
            
            # Add optional dates if they exist
            if loan.approval_date:
                loan_info["approval_date"] = loan.approval_date.isoformat()
            if loan.due_date:
                loan_info["due_date"] = loan.due_date.isoformat()
                
            loans_list.append(loan_info)
            print(f"Added loan from Loans table: {loan_info['loan_id']} - {loan_info['member_name']} - {loan_info['status']}")
        
        # Process pending applications from LoanApplications table
        for application, user in loans_from_applications:
            # Calculate monthly payment for applications
            monthly_payment = float(application.amount) / application.term_months if application.term_months > 0 else 0
            
            loan_info = {
                "id": application.id + 10000,  # Add offset to avoid ID conflicts with Loans table
                "loan_id": f"APP-{application.id:04d}",
                "member_id": user.member_id,
                "member_name": user.fullname,
                "loan_type": application.loan_type,
                "amount": float(application.amount),
                "balance": float(application.amount),  # For applications, balance = original amount
                "interest_rate": 0.0,  # Applications don't have interest rate yet
                "term_months": application.term_months,
                "monthly_payment": monthly_payment,
                "status": application.status,
                "application_date": application.application_date.isoformat() if application.application_date else None,
                "purpose": application.purpose,
                "remarks": application.remarks,
                "source": "applications_table"
            }
            
            loans_list.append(loan_info)
            print(f"Added application from LoanApplications: {loan_info['loan_id']} - {loan_info['member_name']} - PENDING")
        
        # Sort all loans by application date (newest first)
        loans_list.sort(key=lambda x: x['application_date'] or '', reverse=True)
        
        print(f"Returning {len(loans_list)} total loans (from both tables)")
        return jsonify({
            "success": True,
            "loans": loans_list,
            "summary": {
                "total_loans": len(loans_list),
                "from_loans_table": len(loans_from_loans),
                "from_applications_table": len(loans_from_applications)
            }
        })
        
    except Exception as e:
        print(f"Error in loans API: {str(e)}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        
        return jsonify({
            "success": False,
            "error": str(e),
            "message": "Failed to load loans data",
            "loans": []
        }), 500

@app.route('/api/loans/<int:loan_id>')
@admin_required
def api_loan_details(loan_id):
    """API endpoint to get specific loan details from BOTH tables"""
    try:
        print(f"API: /api/loans/{loan_id} endpoint called")
        
        # Check if it's from Loans table (ID < 10000) or LoanApplications table (ID >= 10000)
        if loan_id < 10000:
            # Get from Loans table
            loan_data = db.session.query(
                Loans, Users
            ).join(
                Users, Loans.user_id == Users.id
            ).filter(
                Loans.id == loan_id
            ).first()
            
            if not loan_data:
                return jsonify({
                    "success": False,
                    "error": "Loan not found"
                }), 404
            
            loan, user = loan_data
            
            loan_details = {
                "id": loan.id,
                "loan_id": f"LOAN-{loan.id:04d}",
                "member_id": user.member_id,
                "member_name": user.fullname,
                "loan_type": loan.loan_type,
                "amount": float(loan.amount),
                "balance": float(loan.balance),
                "interest_rate": float(loan.interest_rate),
                "term_months": loan.term_months,
                "monthly_payment": float(loan.monthly_payment),
                "status": loan.status,
                "application_date": loan.application_date.isoformat() if loan.application_date else None,
                "approval_date": loan.approval_date.isoformat() if loan.approval_date else None,
                "due_date": loan.due_date.isoformat() if loan.due_date else None,
                "source": "loans_table"
            }
            
        else:
            # Get from LoanApplications table (remove the offset)
            app_id = loan_id - 10000
            application_data = db.session.query(
                LoanApplications, Users
            ).join(
                Users, LoanApplications.user_id == Users.id
            ).filter(
                LoanApplications.id == app_id
            ).first()
            
            if not application_data:
                return jsonify({
                    "success": False,
                    "error": "Loan application not found"
                }), 404
            
            application, user = application_data
            
            monthly_payment = float(application.amount) / application.term_months if application.term_months > 0 else 0
            
            loan_details = {
                "id": application.id + 10000,
                "loan_id": f"APP-{application.id:04d}",
                "member_id": user.member_id,
                "member_name": user.fullname,
                "loan_type": application.loan_type,
                "amount": float(application.amount),
                "balance": float(application.amount),
                "interest_rate": 0.0,
                "term_months": application.term_months,
                "monthly_payment": monthly_payment,
                "status": application.status,
                "application_date": application.application_date.isoformat() if application.application_date else None,
                "purpose": application.purpose,
                "remarks": application.remarks,
                "source": "applications_table"
            }
        
        return jsonify({
            "success": True,
            "loan": loan_details
        })
        
    except Exception as e:
        print(f"Error in loan details API: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/api/loans/<int:loan_id>/approve', methods=['POST'])
@admin_required
def api_approve_loan(loan_id):
    """API endpoint to approve a loan application"""
    try:
        print(f"API: /api/loans/{loan_id}/approve endpoint called")
        
        # Check if it's from LoanApplications table (ID >= 10000)
        if loan_id < 10000:
            return jsonify({
                "success": False,
                "error": "Can only approve pending applications from LoanApplications table"
            }), 400
        
        # Get the application from LoanApplications table (remove the offset)
        app_id = loan_id - 10000
        application = LoanApplications.query.get(app_id)
        
        if not application:
            return jsonify({
                "success": False,
                "error": "Loan application not found"
            }), 404
        
        if application.status != 'pending':
            return jsonify({
                "success": False,
                "error": "Can only approve pending applications"
            }), 400
        
        # Create a new loan in Loans table
        new_loan = Loans(
            user_id=application.user_id,
            loan_type=application.loan_type,
            amount=application.amount,
            balance=application.amount,  # Initial balance = loan amount
            interest_rate=5.0,  # Default interest rate
            term_months=application.term_months,
            monthly_payment=application.amount / application.term_months,
            status='approved',
            application_date=application.application_date,
            approval_date=datetime.utcnow(),
            due_date=datetime.utcnow() + timedelta(days=application.term_months * 30)
        )
        
        # Update application status
        application.status = 'approved'
        application.remarks = "Application approved and converted to loan"
        
        # Create notification for the user
        user = Users.query.get(application.user_id)
        notification = Notifications(
            user_id=application.user_id,
            title="Loan Application Approved",
            message=f"Your {application.loan_type} loan application for ₱{application.amount:,.2f} has been approved and is now active.",
            notification_type="success"
        )
        
        db.session.add(new_loan)
        db.session.add(notification)
        db.session.commit()
        
        print(f"Application {app_id} approved and converted to loan {new_loan.id}")
        
        return jsonify({
            "success": True,
            "message": "Loan application approved successfully",
            "new_loan_id": new_loan.id
        })
        
    except Exception as e:
        db.session.rollback()
        print(f"Error approving loan: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/api/loans/<int:loan_id>/reject', methods=['POST'])
@admin_required
def api_reject_loan(loan_id):
    """API endpoint to reject a loan application"""
    try:
        print(f"API: /api/loans/{loan_id}/reject endpoint called")
        
        data = request.get_json()
        remarks = data.get('remarks', 'No reason provided')
        
        # Check if it's from LoanApplications table (ID >= 10000)
        if loan_id < 10000:
            # Reject loan from Loans table
            loan = Loans.query.get(loan_id)
            if not loan:
                return jsonify({
                    "success": False,
                    "error": "Loan not found"
                }), 404
            
            loan.status = 'rejected'
            
            # Create notification for the user
            notification = Notifications(
                user_id=loan.user_id,
                title="Loan Rejected",
                message=f"Your {loan.loan_type} loan for ₱{loan.amount:,.2f} has been rejected. Remarks: {remarks}",
                notification_type="warning"
            )
            
        else:
            # Reject application from LoanApplications table (remove the offset)
            app_id = loan_id - 10000
            application = LoanApplications.query.get(app_id)
            
            if not application:
                return jsonify({
                    "success": False,
                    "error": "Loan application not found"
                }), 404
            
            application.status = 'rejected'
            application.remarks = remarks
            
            # Create notification for the user
            notification = Notifications(
                user_id=application.user_id,
                title="Loan Application Rejected",
                message=f"Your {application.loan_type} loan application for ₱{application.amount:,.2f} has been rejected. Remarks: {remarks}",
                notification_type="warning"
            )
        
        db.session.add(notification)
        db.session.commit()
        
        return jsonify({
            "success": True,
            "message": "Loan rejected successfully"
        })
        
    except Exception as e:
        db.session.rollback()
        print(f"Error rejecting loan: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/api/loans/test')
def api_loans_test():
    """Test endpoint to check if loans API is working"""
    try:
        print("TEST API: /api/loans/test endpoint called")
        
        # Check both tables
        loans_count = Loans.query.count()
        applications_count = LoanApplications.query.count()
        
        return jsonify({
            "success": True,
            "message": "Loans API is working",
            "loans_count": loans_count,
            "applications_count": applications_count,
            "test_data": [
                {
                    "id": 1,
                    "loan_id": "LOAN-0001",
                    "member_id": "HIA-001",
                    "member_name": "Test User",
                    "loan_type": "Emergency Loan",
                    "amount": 15000.0,
                    "balance": 10500.0,
                    "interest_rate": 5.0,
                    "term_months": 12,
                    "monthly_payment": 1250.0,
                    "status": "approved",
                    "application_date": "2024-01-15T00:00:00",
                    "source": "loans_table"
                },
                {
                    "id": 10001,
                    "loan_id": "APP-0001",
                    "member_id": "HIA-002",
                    "member_name": "Test User 2",
                    "loan_type": "Regular Loan",
                    "amount": 20000.0,
                    "balance": 20000.0,
                    "interest_rate": 0.0,
                    "term_months": 12,
                    "monthly_payment": 1666.67,
                    "status": "pending",
                    "application_date": "2024-01-16T00:00:00",
                    "source": "applications_table"
                }
            ]
        })
        
    except Exception as e:
        print(f"Error in test API: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/api/debug/loans')
def debug_loans():
    """Debug endpoint to check loan data from both tables"""
    try:
        # Check all tables
        users_count = Users.query.count()
        loans_count = Loans.query.count()
        applications_count = LoanApplications.query.count()
        
        # Get sample data from both tables
        loans = Loans.query.limit(3).all()
        applications = LoanApplications.query.limit(3).all()
        
        loans_data = []
        for loan in loans:
            user = Users.query.get(loan.user_id)
            loans_data.append({
                'table': 'Loans',
                'loan_id': loan.id,
                'user_id': loan.user_id,
                'user_exists': user is not None,
                'user_name': user.fullname if user else 'Unknown',
                'loan_type': loan.loan_type,
                'amount': float(loan.amount),
                'status': loan.status
            })
        
        for application in applications:
            user = Users.query.get(application.user_id)
            loans_data.append({
                'table': 'LoanApplications',
                'loan_id': application.id,
                'user_id': application.user_id,
                'user_exists': user is not None,
                'user_name': user.fullname if user else 'Unknown',
                'loan_type': application.loan_type,
                'amount': float(application.amount),
                'status': application.status
            })
        
        return jsonify({
            'users_count': users_count,
            'loans_count': loans_count,
            'applications_count': applications_count,
            'sample_data': loans_data,
            'tables_exist': True
        })
        
    except Exception as e:
        return jsonify({
            'error': str(e),
            'tables_exist': False
        }), 500

if __name__ == "__main__":
    # Import timedelta
    from datetime import timedelta
    
    # Setup database on startup
    with app.app_context():
        setup_database(app)
    print("Server started! Access at http://127.0.0.1:5000")
    print("Admin login: username='admin', password='password123'")
    print("User login: username='juan.dela.cruz', password='password123'")
    app.run(debug=True)
    
@app.route('/api/my-savings')
@login_required
def api_my_savings():
    """API endpoint to get current user's savings data from database"""
    try:
        user_id = session["user_id"]
        print(f"API: /api/my-savings endpoint called for user {user_id}")
        
        # Get savings account
        savings = Savings.query.filter_by(user_id=user_id).first()
        
        if not savings:
            return jsonify({
                "success": True,
                "savings_data": {},
                "transactions": []
            })
        
        # Get savings transactions
        transactions = Transactions.query.filter_by(
            user_id=user_id
        ).filter(
            Transactions.transaction_type.in_(['savings_deposit', 'savings_withdrawal', 'interest_earned'])
        ).order_by(Transactions.transaction_date.desc()).limit(20).all()
        
        # Calculate monthly statistics
        current_month = datetime.utcnow().month
        current_year = datetime.utcnow().year
        
        # Monthly deposits
        monthly_deposits = db.session.query(db.func.sum(Transactions.amount)).filter(
            Transactions.user_id == user_id,
            Transactions.transaction_type == 'savings_deposit',
            db.extract('month', Transactions.transaction_date) == current_month,
            db.extract('year', Transactions.transaction_date) == current_year
        ).scalar() or 0
        
        # Monthly withdrawals
        monthly_withdrawals = db.session.query(db.func.sum(Transactions.amount)).filter(
            Transactions.user_id == user_id,
            Transactions.transaction_type == 'savings_withdrawal',
            db.extract('month', Transactions.transaction_date) == current_month,
            db.extract('year', Transactions.transaction_date) == current_year
        ).scalar() or 0
        
        # Monthly change percentage (simplified calculation)
        last_month_balance = float(savings.balance) * 0.88  # 12% growth assumption
        monthly_change = ((float(savings.balance) - last_month_balance) / last_month_balance * 100) if last_month_balance > 0 else 12.5
        
        # Prepare savings data
        savings_data = {
            "balance": float(savings.balance),
            "available_balance": float(savings.balance),  # In real app, you might have hold amounts
            "hold_amount": 0.0,
            "monthly_deposit": float(monthly_deposits),
            "monthly_withdrawal": float(abs(monthly_withdrawals)),
            "interest_rate": 3.2,  # Fixed interest rate for demo
            "yearly_interest": float(savings.balance) * 0.032,  # 3.2% yearly interest
            "monthly_change": round(monthly_change, 1)
        }
        
        # Prepare transactions data
        transactions_data = []
        for transaction in transactions:
            transactions_data.append({
                "id": transaction.id,
                "transaction_type": transaction.transaction_type,
                "amount": float(transaction.amount),
                "description": transaction.description,
                "transaction_date": transaction.transaction_date.isoformat() if transaction.transaction_date else None,
                "status": transaction.status,
                "reference_number": transaction.reference_number
            })
        
        print(f"Returning savings data for user {user_id}: balance P{savings_data['balance']:,.2f}")
        
        return jsonify({
            "success": True,
            "savings_data": savings_data,
            "transactions": transactions_data
        })
        
    except Exception as e:
        print(f"Error in my savings API: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e),
            "message": "Failed to load savings data",
            "savings_data": {},
            "transactions": []
        }), 500

@app.route('/api/deposit-funds', methods=['POST'])
@login_required
def api_deposit_funds():
    """API endpoint to process savings deposit"""
    try:
        user_id = session["user_id"]
        data = request.get_json()
        
        amount = float(data.get('amount', 0))
        payment_method = data.get('payment_method', '')
        fee = float(data.get('fee', 0))
        
        print(f"Processing deposit for user {user_id}: P{amount:,.2f} via {payment_method}")
        
        if amount <= 0:
            return jsonify({"success": False, "error": "Invalid deposit amount"}), 400
        
        # Get or create savings account
        savings = Savings.query.filter_by(user_id=user_id).first()
        if not savings:
            savings = Savings(user_id=user_id, balance=0.0)
            db.session.add(savings)
        
        # Update savings balance
        savings.balance += amount
        savings.last_updated = datetime.utcnow()
        
        # Create transaction record
        transaction = Transactions(
            user_id=user_id,
            transaction_type="savings_deposit",
            amount=amount,
            description=f"Savings deposit via {payment_method} - P{amount:,.2f}",
            reference_number=f"DP{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
            status="completed",
            transaction_date=datetime.utcnow()
        )
        
        # Create notification
        notification = Notifications(
            user_id=user_id,
            title="Deposit Processed",
            message=f"Your deposit of P{amount:,.2f} has been processed successfully. New balance: P{savings.balance:,.2f}",
            notification_type="success"
        )
        
        db.session.add(transaction)
        db.session.add(notification)
        db.session.commit()
        
        return jsonify({
            "success": True,
            "message": "Deposit processed successfully",
            "new_balance": float(savings.balance)
        })
        
    except Exception as e:
        db.session.rollback()
        print(f"Error processing deposit: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/withdraw-funds', methods=['POST'])
@login_required
def api_withdraw_funds():
    """API endpoint to process savings withdrawal"""
    try:
        user_id = session["user_id"]
        data = request.get_json()
        
        amount = float(data.get('amount', 0))
        payment_method = data.get('payment_method', '')
        fee = float(data.get('fee', 0))
        
        print(f"Processing withdrawal for user {user_id}: P{amount:,.2f} via {payment_method}")
        
        if amount <= 0:
            return jsonify({"success": False, "error": "Invalid withdrawal amount"}), 400
        
        # Get savings account
        savings = Savings.query.filter_by(user_id=user_id).first()
        if not savings:
            return jsonify({"success": False, "error": "Savings account not found"}), 404
        
        # Check if sufficient balance
        if savings.balance < amount:
            return jsonify({"success": False, "error": "Insufficient funds for withdrawal"}), 400
        
        # Update savings balance
        savings.balance -= amount
        savings.last_updated = datetime.utcnow()
        
        # Create transaction record
        transaction = Transactions(
            user_id=user_id,
            transaction_type="savings_withdrawal",
            amount=-amount,
            description=f"Savings withdrawal via {payment_method} - P{amount:,.2f}",
            reference_number=f"WD{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
            status="completed",
            transaction_date=datetime.utcnow()
        )
        
        # Create notification
        notification = Notifications(
            user_id=user_id,
            title="Withdrawal Processed",
            message=f"Your withdrawal of P{amount:,.2f} has been processed successfully. New balance: P{savings.balance:,.2f}",
            notification_type="success"
        )
        
        db.session.add(transaction)
        db.session.add(notification)
        db.session.commit()
        
        return jsonify({
            "success": True,
            "message": "Withdrawal processed successfully",
            "new_balance": float(savings.balance)
        })
        
    except Exception as e:
        db.session.rollback()
        print(f"Error processing withdrawal: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500    