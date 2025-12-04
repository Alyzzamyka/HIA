from flask import Blueprint, request, session, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from datetime import datetime
from models import db, Users, Savings, Loans, CapitalShares, EmployeeDetails, Transactions, Notifications, LoanApplications
from auth import login_required, admin_required
from models import get_user_dashboard_data, get_admin_dashboard_data, generate_employee_id, generate_member_id  

api_bp = Blueprint('api', __name__)

def get_current_user():
    """Get current user with proper error handling"""
    if 'user_id' not in session:
        return None
    
    user = Users.query.get(session['user_id'])
    if not user:
        session.clear()
        return None
    
    return user

def get_recent_activity():
    """Get recent activity for dashboard (combines loans, applications, and user registrations)"""
    try:
        recent_activities = []
        
        # Get recent loan applications (last 10)
        recent_applications = LoanApplications.query.order_by(
            LoanApplications.application_date.desc()
        ).limit(10).all()
        
        for app in recent_applications:
            user = Users.query.get(app.user_id)
            recent_activities.append({
                "id": f"app_{app.id}",
                "date": app.application_date,
                "member_name": user.fullname if user else "Unknown",
                "member_id": user.member_id if user else "N/A",
                "type": app.loan_type,
                "amount": float(app.amount),
                "status": app.status.capitalize(),
                "category": "loans"
            })
        
        # Get recent user registrations (last 10)
        recent_users = Users.query.filter_by(role='user').order_by(
            Users.date_joined.desc()
        ).limit(10).all()
        
        for user in recent_users:
            recent_activities.append({
                "id": f"user_{user.id}",
                "date": user.date_joined,
                "member_name": user.fullname,
                "member_id": user.member_id,
                "type": "Member Registration",
                "amount": "N/A",
                "status": "Completed",
                "category": "members"
            })
        
        # Get recent loan approvals (last 10)
        recent_loans = Loans.query.filter(
            Loans.approval_date.isnot(None)
        ).order_by(
            Loans.approval_date.desc()
        ).limit(10).all()
        
        for loan in recent_loans:
            user = Users.query.get(loan.user_id)
            recent_activities.append({
                "id": f"loan_{loan.id}",
                "date": loan.approval_date,
                "member_name": user.fullname if user else "Unknown",
                "member_id": user.member_id if user else "N/A",
                "type": loan.loan_type,
                "amount": float(loan.amount),
                "status": loan.status.capitalize(),
                "category": "loans"
            })
        
        # Sort all activities by date (newest first) and take top 6
        recent_activities.sort(key=lambda x: x['date'], reverse=True)
        return recent_activities[:6]
        
    except Exception as e:
        print(f"Error getting recent activity: {e}")
        return []

@api_bp.route("/dashboard-data")
@login_required
def api_dashboard_data():
    try:
        user_id = session["user_id"]
        user = Users.query.get(user_id)
        
        if not user:
            return jsonify({"error": "User not found"}), 404
        
        if user.role == 'admin':
            # Return admin dashboard data
            admin_data = get_admin_dashboard_data()
            return jsonify({
                "role": "admin",
                "total_users": admin_data['total_users'],
                "total_loans": admin_data['total_loans'],
                "total_savings": float(admin_data['total_savings']),
                "total_shares": float(admin_data['total_shares']),
                "pending_loans": admin_data['pending_loans'],
                "active_loans": admin_data['active_loans'],
                "savings_growth": admin_data['savings_growth'],
                "loans_growth": admin_data['loans_growth'],
                "users_growth": admin_data['users_growth']
            })
        else:
            # Return user dashboard data
            savings = Savings.query.filter_by(user_id=user_id).first()
            savings_balance = savings.balance if savings else 0.0
            
            active_loans = Loans.query.filter_by(user_id=user_id, status='active').all()
            loan_balance = sum(loan.balance for loan in active_loans)
            
            shares = CapitalShares.query.filter_by(user_id=user_id).first()
            shares_value = shares.total_value if shares else 0.0
            
            upcoming_payment = sum(loan.monthly_payment for loan in active_loans)
            
            savings_trend = "positive" if savings_balance > 0 else "neutral"
            loans_trend = "negative" if loan_balance > 0 else "positive"
            shares_trend = "positive" if shares_value > 0 else "neutral"
            
            recent_transactions = Transactions.query.filter_by(
                user_id=user_id
            ).order_by(Transactions.transaction_date.desc()).limit(5).all()
            
            transactions_data = []
            for transaction in recent_transactions:
                transactions_data.append({
                    "id": transaction.id,
                    "type": transaction.transaction_type,
                    "description": transaction.description,
                    "amount": float(transaction.amount),
                    "date": transaction.transaction_date.strftime("%Y-%m-%d"),
                    "status": transaction.status
                })
            
            unread_notifications = Notifications.query.filter_by(
                user_id=user_id, 
                is_read=False
            ).count()
            
            return jsonify({
                "role": "user",
                "savings_balance": savings_balance,
                "loan_balance": loan_balance,
                "shares_value": shares_value,
                "upcoming_payment": upcoming_payment,
                "savings_trend": savings_trend,
                "loans_trend": loans_trend,
                "shares_trend": shares_trend,
                "recent_transactions": transactions_data,
                "unread_notifications": unread_notifications,
                "user": {
                    "fullname": user.fullname,
                    "member_id": user.member_id,
                    "email": user.email
                }
            })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@api_bp.route("/admin-dashboard-data")
@admin_required
def api_admin_dashboard_data():
    try:
        admin_data = get_admin_dashboard_data()
        
        # Format recent users
        recent_users_data = []
        for user in admin_data['recent_users']:
            recent_users_data.append({
                "id": user.id,
                "name": user.fullname,
                "member_id": user.member_id,
                "date_joined": user.date_joined.strftime("%Y-%m-%d") if user.date_joined else "N/A",
                "status": "Active"
            })
        
        # Format recent applications
        recent_apps_data = []
        for app in admin_data['recent_applications']:
            user = Users.query.get(app.user_id)
            recent_apps_data.append({
                "id": app.id,
                "applicant": user.fullname if user else "Unknown",
                "loan_type": app.loan_type,
                "amount": float(app.amount),
                "application_date": app.application_date.strftime("%Y-%m-%d") if app.application_date else "N/A",
                "status": app.status
            })
        
        # Get recent activity for the dashboard table
        recent_activity = get_recent_activity()
        
        return jsonify({
            "success": True,
            "stats": {
                "total_users": admin_data['total_users'],
                "total_loans": admin_data['total_loans'],
                "total_savings": float(admin_data['total_savings']),
                "total_shares": float(admin_data['total_shares']),
                "pending_loans": admin_data['pending_loans'],
                "active_loans": admin_data['active_loans']
            },
            "growth": {
                "savings": admin_data['savings_growth'],
                "loans": admin_data['loans_growth'],
                "users": admin_data['users_growth']
            },
            "recent_users": recent_users_data,
            "recent_applications": recent_apps_data,
            "recent_activity": recent_activity
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@api_bp.route("/savings-data")
@admin_required
def api_savings_data():
    """API endpoint to get savings statistics"""
    try:
        # Get total savings
        total_savings_result = db.session.query(db.func.sum(Savings.balance)).scalar()
        total_savings = float(total_savings_result) if total_savings_result else 0.0
        
        # Get active depositors (users with savings > 0)
        active_depositors = db.session.query(Savings).filter(Savings.balance > 0).count()
        
        # Get average balance
        total_users_with_savings = db.session.query(Savings).filter(Savings.balance > 0).count()
        average_balance = total_savings / total_users_with_savings if total_users_with_savings > 0 else 0
        
        # Calculate growth (simplified - in real app, compare with previous period)
        savings_growth = 12.5  # This would be calculated from historical data
        depositors_growth = 8.3  # This would be calculated from historical data
        
        return jsonify({
            "success": True,
            "total_savings": total_savings,
            "active_depositors": active_depositors,
            "average_balance": average_balance,
            "savings_growth": savings_growth,
            "depositors_growth": depositors_growth
        })
        
    except Exception as e:
        print(f"Error in savings data API: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@api_bp.route("/savings-accounts")
@admin_required
def api_savings_accounts():
    """API endpoint to get all savings accounts"""
    try:
        # Get all savings accounts with user information
        savings_accounts = db.session.query(
            Savings, Users
        ).join(
            Users, Savings.user_id == Users.id
        ).filter(
            Users.role == 'user'
        ).order_by(
            Savings.balance.desc()
        ).all()
        
        accounts_data = []
        for savings, user in savings_accounts:
            accounts_data.append({
                "member_id": user.member_id,
                "fullname": user.fullname,
                "balance": float(savings.balance),
                "last_updated": savings.last_updated.isoformat() if savings.last_updated else None
            })
        
        return jsonify(accounts_data)
        
    except Exception as e:
        print(f"Error in savings accounts API: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@api_bp.route("/capital-data")
@admin_required
def api_capital_data():
    """API endpoint to get capital shares statistics"""
    try:
        # Get total shares count
        total_shares_result = db.session.query(db.func.sum(CapitalShares.shares_count)).scalar()
        total_shares = int(total_shares_result) if total_shares_result else 0
        
        # Get share value (assuming fixed value for now)
        share_value = 100.0  # This could be dynamic in a real application
        
        # Get total capital value
        total_capital_result = db.session.query(db.func.sum(CapitalShares.total_value)).scalar()
        total_capital = float(total_capital_result) if total_capital_result else 0.0
        
        # Get active shareholders (users with shares > 0)
        active_shareholders = db.session.query(CapitalShares).filter(CapitalShares.shares_count > 0).count()
        
        # Get average shares per shareholder
        total_shareholders = db.session.query(CapitalShares).filter(CapitalShares.shares_count > 0).count()
        average_shares = total_shares / total_shareholders if total_shareholders > 0 else 0
        
        # Get total members
        total_members = Users.query.filter_by(role='user').count()
        
        return jsonify({
            "success": True,
            "total_shares": total_shares,
            "share_value": share_value,
            "total_capital": total_capital,
            "active_shareholders": active_shareholders,
            "average_shares": average_shares,
            "total_members": total_members
        })
        
    except Exception as e:
        print(f"Error in capital data API: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@api_bp.route("/notifications")
@admin_required
def api_notifications():
    """API endpoint to get admin notifications"""
    try:
        user_id = session["user_id"]
        notifications = Notifications.query.filter(
            Notifications.user_id == user_id
        ).order_by(
            Notifications.created_date.desc()
        ).limit(10).all()
        
        notifications_data = []
        for notification in notifications:
            notifications_data.append({
                "id": notification.id,
                "title": notification.title,
                "message": notification.message,
                "type": notification.notification_type,
                "is_read": notification.is_read,
                "created_date": notification.created_date.isoformat() if notification.created_date else None
            })
        
        return jsonify(notifications_data)
        
    except Exception as e:
        print(f"Error in notifications API: {e}")
        return jsonify([])

@api_bp.route("/notifications/mark-read", methods=["POST"])
@admin_required
def api_mark_notifications_read():
    """API endpoint to mark notifications as read"""
    try:
        data = request.get_json()
        notification_id = data.get('notification_id') if data else None
        
        user_id = session["user_id"]
        
        if notification_id:
            # Mark specific notification as read
            notification = Notifications.query.get(notification_id)
            if notification and notification.user_id == user_id:
                notification.is_read = True
        else:
            # Mark all notifications as read
            Notifications.query.filter_by(
                user_id=user_id,
                is_read=False
            ).update({'is_read': True})
        
        db.session.commit()
        return jsonify({"success": True})
        
    except Exception as e:
        db.session.rollback()
        print(f"Error marking notifications as read: {e}")
        return jsonify({"success": False, "error": str(e)}), 500

@api_bp.route("/loan-applications")
@admin_required
def api_loan_applications():
    """API endpoint to get all loan applications"""
    try:
        applications = LoanApplications.query.order_by(
            LoanApplications.application_date.desc()
        ).all()
        
        applications_data = []
        for app in applications:
            user = Users.query.get(app.user_id)
            applications_data.append({
                "id": app.id,
                "member_id": user.member_id if user else "N/A",
                "applicant_name": user.fullname if user else "Unknown",
                "loan_type": app.loan_type,
                "amount": float(app.amount),
                "term_months": app.term_months,
                "purpose": app.purpose,
                "status": app.status,
                "application_date": app.application_date.isoformat() if app.application_date else None,
                "remarks": app.remarks
            })
        
        return jsonify(applications_data)
        
    except Exception as e:
        print(f"Error in loan applications API: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@api_bp.route("/members")
@admin_required
def api_members():
    """API endpoint to get all members"""
    try:
        members = Users.query.filter_by(role='user').all()
        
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
        print(f"Error in members API: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500
        
@api_bp.route("/members/delete/<int:member_id>", methods=["DELETE"])
@admin_required
def api_delete_member(member_id):
    """API endpoint to delete a member"""
    try:
        member = Users.query.get(member_id)
        
        if not member:
            return jsonify({
                "success": False,
                "error": "Member not found"
            }), 404
        
        if member.role == 'admin':
            return jsonify({
                "success": False,
                "error": "Cannot delete admin user"
            }), 400
        
        # Delete related records
        Savings.query.filter_by(user_id=member_id).delete()
        CapitalShares.query.filter_by(user_id=member_id).delete()
        Loans.query.filter_by(user_id=member_id).delete()
        Transactions.query.filter_by(user_id=member_id).delete()
        Notifications.query.filter_by(user_id=member_id).delete()
        EmployeeDetails.query.filter_by(user_id=member_id).delete()
        LoanApplications.query.filter_by(user_id=member_id).delete()
        
        # Delete the user
        db.session.delete(member)
        db.session.commit()
        
        return jsonify({
            "success": True,
            "message": "Member deleted successfully"
        })
        
    except Exception as e:
        db.session.rollback()
        print(f"Error deleting member: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@api_bp.route("/members/add", methods=["POST"])
@admin_required
def api_add_member():
    """API endpoint to add new member"""
    try:
        print("API: /api/members/add endpoint called")
        
        # Check if request is JSON
        if not request.is_json:
            return jsonify({
                "success": False,
                "error": "Content-Type must be application/json"
            }), 400
        
        data = request.get_json()
        print(f"API: Received data: {data}")
        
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

# Test endpoints
@api_bp.route("/test")
def api_test():
    """Test endpoint to verify API is working"""
    return jsonify({"message": "API is working", "status": "success"})

@api_bp.route("/members/add/test", methods=["POST", "GET"])
def api_add_member_test():
    """Test endpoint for adding members"""
    try:
        print("TEST API: /api/members/add/test endpoint called")
        
        if request.method == 'POST':
            data = request.get_json()
            print(f"TEST API: Received POST data: {data}")
            return jsonify({
                "success": True,
                "message": "Test endpoint working",
                "received_data": data
            })
        else:
            return jsonify({
                "success": True,
                "message": "Test endpoint is accessible via GET"
            })
            
    except Exception as e:
        print(f"Error in test API: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500
        
@api_bp.route("/loan-applications/apply", methods=["POST"])
@login_required
def api_apply_for_loan():
    """API endpoint to submit a new loan application"""
    try:
        print("API: /api/loan-applications/apply endpoint called")
        
        # Get current user with proper validation
        user = get_current_user()
        if not user:
            return jsonify({
                "success": False,
                "error": "User not authenticated"
            }), 401
        
        print(f"Processing loan application for user: {user.username} (ID: {user.id}, Role: {user.role})")
        
        # Check if request is JSON
        if not request.is_json:
            return jsonify({
                "success": False,
                "error": "Content-Type must be application/json"
            }), 400
        
        data = request.get_json()
        print(f"API: Received loan application data: {data}")
        
        # Validate required fields
        required_fields = ['loan_type', 'amount', 'purpose', 'term_months']
        missing_fields = [field for field in required_fields if not data.get(field)]
        
        if missing_fields:
            return jsonify({
                "success": False,
                "error": f"Missing required fields: {', '.join(missing_fields)}"
            }), 400
        
        user_id = session["user_id"]
        
        # Check if user has pending applications
        pending_applications = LoanApplications.query.filter_by(
            user_id=user_id, 
            status='pending'
        ).count()
        
        if pending_applications > 0:
            return jsonify({
                "success": False,
                "error": "You already have a pending loan application. Please wait for it to be processed."
            }), 400
        
        # Create loan application
        loan_application = LoanApplications(
            user_id=user_id,
            loan_type=data['loan_type'],
            amount=float(data['amount']),
            purpose=data['purpose'],
            term_months=int(data['term_months']),
            status='pending',
            application_date=datetime.utcnow()
        )
        
        # Add special type if provided
        if data.get('special_type'):
            loan_application.loan_type = f"{data['loan_type']} - {data['special_type']}"
        
        db.session.add(loan_application)
        db.session.commit()
        
        print(f"Loan application created successfully with ID: {loan_application.id}")
        
        # Create notification for the user
        notification = Notifications(
            user_id=user_id,
            title="Loan Application Submitted",
            message=f"Your {data['loan_type']} application for ₱{float(data['amount']):,.2f} has been submitted and is under review.",
            notification_type="success"
        )
        
        db.session.add(notification)
        db.session.commit()
        
        return jsonify({
            "success": True,
            "message": "Loan application submitted successfully!",
            "application_id": loan_application.id
        })
        
    except Exception as e:
        db.session.rollback()
        print(f"Error submitting loan application: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

# Add user notifications endpoint
@api_bp.route("/user-notifications")
@login_required
def api_user_notifications():
    """API endpoint to get user notifications"""
    try:
        user_id = session["user_id"]
        notifications = Notifications.query.filter(
            Notifications.user_id == user_id
        ).order_by(
            Notifications.created_date.desc()
        ).limit(10).all()
        
        notifications_data = []
        for notification in notifications:
            notifications_data.append({
                "id": notification.id,
                "title": notification.title,
                "message": notification.message,
                "type": notification.notification_type,
                "is_read": notification.is_read,
                "created_date": notification.created_date.isoformat() if notification.created_date else None
            })
        
        return jsonify(notifications_data)
        
    except Exception as e:
        print(f"Error in user notifications API: {e}")
        return jsonify([])

# Add mark user notifications as read endpoint
@api_bp.route("/user-notifications/mark-read", methods=["POST"])
@login_required
def api_mark_user_notifications_read():
    """API endpoint to mark user notifications as read"""
    try:
        data = request.get_json()
        notification_id = data.get('notification_id') if data else None
        
        user_id = session["user_id"]
        
        if notification_id:
            # Mark specific notification as read
            notification = Notifications.query.get(notification_id)
            if notification and notification.user_id == user_id:
                notification.is_read = True
        else:
            # Mark all notifications as read
            Notifications.query.filter_by(
                user_id=user_id,
                is_read=False
            ).update({'is_read': True})
        
        db.session.commit()
        return jsonify({"success": True})
        
    except Exception as e:
        db.session.rollback()
        print(f"Error marking user notifications as read: {e}")
        return jsonify({"success": False, "error": str(e)}), 500