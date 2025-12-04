from flask import render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import check_password_hash
from datetime import datetime, timedelta
from models import db, Users, Savings, Loans, CapitalShares, EmployeeDetails, Transactions, Notifications, LoanApplications
from models import get_user_dashboard_data, get_admin_dashboard_data, generate_member_id, generate_employee_id, create_sample_data
from auth import login_required, admin_required

def init_routes(app):
    
    @app.route("/DashboardOverview")
    def dashboardover():
        if "user_id" not in session:
             return redirect(url_for("login"))

        return render_template("/Admin/DashboardOverview.html")
    
       
    @app.route("/LoanManagement")
    def loans():
        if "user_id" not in session:
             return redirect(url_for("login"))

        return render_template("/Admin/LoanManagement.html")
    

    @app.route("/MembersManagement")
    def members():
        if "user_id" not in session:
             return redirect(url_for("login"))

        return render_template("/Admin/MembersManagement.html")
    

    @app.route("/ReportsAnalytics")
    def reports():
        if "user_id" not in session:
             return redirect(url_for("login"))

        return render_template("/Admin/ReportsAnalytics.html")
    

    @app.route("/SavingsCapital")
    def savings():
        if "user_id" not in session:
             return redirect(url_for("login"))

        return render_template("/Admin/SavingsCapital.html")
    

    @app.route("/Settings")
    def settings():
        if "user_id" not in session:
             return redirect(url_for("login"))

        return render_template("/Admin/Settings.html")


    @app.route("/")
    def home():
        if "user_id" not in session:
            return redirect(url_for("login"))
        return redirect(url_for("dashboard"))

    @app.route("/dashboard")
    @login_required
    def dashboard():
        user = Users.query.get(session["user_id"])
        
        if user and user.role == 'admin':
            return redirect(url_for("admin_dashboard"))
        else:
            return redirect(url_for("user_dashboard"))

    @app.route("/user-dashboard")
    @login_required
    def user_dashboard():
        user = Users.query.get(session["user_id"])
        if user and user.role == 'admin':
            return redirect(url_for("admin_dashboard"))
        
        user_data = get_user_dashboard_data(session["user_id"])
        return render_template("/User/UserDashboard.html", **user_data)

    @app.route("/admin-dashboard")
    @admin_required
    def admin_dashboard():
        """Admin dashboard route with all required template variables"""
        try:
            # Get admin dashboard data
            admin_data = get_admin_dashboard_data()
            
            # Get current user
            user = Users.query.get(session["user_id"])
            
            # Add user information
            if user:
                admin_data['user'] = user
                admin_data['user_name'] = user.fullname
                admin_data['user_initials'] = ''.join([name[0].upper() for name in user.fullname.split()[:2]])
            else:
                admin_data['user'] = None
                admin_data['user_name'] = "Administrator"
                admin_data['user_initials'] = "AU"
            
            # Add all template variables that might be referenced
            template_vars = {
                'notification': None,
                'notifications': [],
                'unread_notifications': 0,
                'message': None,
                'messages': [],
                'unread_messages': 0,
                'flash_messages': [],
                'current_page': 'dashboard',
                'dark_mode': False,
                'sidebar_open': False,
                'is_mobile': False,
                'show_notifications': False,
                'show_messages': False,
                'show_profile_dropdown': False
            }
            
            # Merge admin data with template variables
            merged_data = {**template_vars, **admin_data}
            
            return render_template("/Admin/AdminDashboard.html", **merged_data)
            
        except Exception as e:
            flash(f"Error loading admin dashboard: {str(e)}", "danger")
            return redirect(url_for("dashboard"))

    @app.route("/api/dashboard-data")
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

    @app.route("/api/admin-dashboard-data")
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
                "recent_applications": recent_apps_data
            })
            
        except Exception as e:
            return jsonify({"error": str(e)}), 500
        
    # ADMIN ROUTES
    @app.route("/admin/members")
    @admin_required
    def admin_members():
        """Admin page to manage members"""
        users = Users.query.filter_by(role='user').all()
        return render_template("/Admin/Members.html", users=users)

    @app.route("/admin/add-member", methods=["GET", "POST"])
    @admin_required
    def admin_add_member():
        """Admin page to add new members"""
        if request.method == "POST":
            from werkzeug.security import generate_password_hash
            
            fullname = request.form["fullname"]
            username = request.form["username"]
            password = request.form["password"]
            email = request.form["email"]
            phone = request.form["phone"]
            address = request.form["address"]
            
            # Check if username already exists
            existing_user = Users.query.filter_by(username=username).first()
            if existing_user:
                flash("Username already exists!", "danger")
                return redirect(url_for("admin_add_member"))
            
            hashed_password = generate_password_hash(password)
            member_id = generate_member_id()
            
            new_user = Users(
                fullname=fullname, 
                username=username, 
                password=hashed_password,
                member_id=member_id,
                email=email,
                phone=phone,
                address=address,
                role='user'
            )
            
            try:
                db.session.add(new_user)
                db.session.commit()
                
                create_sample_data(new_user.id)
                
                flash(f"Member {fullname} added successfully!", "success")
                return redirect(url_for("admin_members"))
            except Exception as e:
                db.session.rollback()
                flash("An error occurred while adding member. Please try again.", "danger")
                return redirect(url_for("admin_add_member"))
        
        return render_template("/Admin/AddMember.html")

    @app.route("/admin/edit-member/<int:user_id>", methods=["GET", "POST"])
    @admin_required
    def admin_edit_member(user_id):
        """Admin page to edit member details"""
        user = Users.query.get_or_404(user_id)
        
        if request.method == "POST":
            user.fullname = request.form["fullname"]
            user.email = request.form["email"]
            user.phone = request.form["phone"]
            user.address = request.form["address"]
            
            try:
                db.session.commit()
                flash(f"Member {user.fullname} updated successfully!", "success")
                return redirect(url_for("admin_members"))
            except Exception as e:
                db.session.rollback()
                flash("An error occurred while updating member.", "danger")
        
        return render_template("/Admin/EditMember.html", user=user)

    @app.route("/admin/delete-member/<int:user_id>", methods=["POST"])
    @admin_required
    def admin_delete_member(user_id):
        """Delete a member"""
        user = Users.query.get_or_404(user_id)
        
        try:
            # Delete related records first
            Savings.query.filter_by(user_id=user_id).delete()
            CapitalShares.query.filter_by(user_id=user_id).delete()
            Loans.query.filter_by(user_id=user_id).delete()
            Transactions.query.filter_by(user_id=user_id).delete()
            Notifications.query.filter_by(user_id=user_id).delete()
            EmployeeDetails.query.filter_by(user_id=user_id).delete()
            LoanApplications.query.filter_by(user_id=user_id).delete()
            
            # Delete the user
            db.session.delete(user)
            db.session.commit()
            
            flash(f"Member {user.fullname} deleted successfully!", "success")
        except Exception as e:
            db.session.rollback()
            flash("An error occurred while deleting member.", "danger")
        
        return redirect(url_for("admin_members"))

    @app.route("/admin/loans")
    @admin_required
    def admin_loans():
        """Admin page to manage loans"""
        loans = Loans.query.all()
        loan_applications = LoanApplications.query.all()
        return render_template("/Admin/Loans.html", loans=loans, loan_applications=loan_applications)

    @app.route("/admin/process-loan/<int:application_id>", methods=["POST"])
    @admin_required
    def admin_process_loan(application_id):
        """Process loan application (approve/reject)"""
        application = LoanApplications.query.get_or_404(application_id)
        action = request.form.get('action')
        remarks = request.form.get('remarks', '')
        
        if action == 'approve':
            # Create loan record
            new_loan = Loans(
                user_id=application.user_id,
                loan_type=application.loan_type,
                amount=application.amount,
                balance=application.amount,
                interest_rate=5.0,  # Default interest rate
                term_months=application.term_months,
                monthly_payment=application.amount / application.term_months,
                status='approved',
                application_date=application.application_date,
                approval_date=datetime.utcnow(),
                due_date=datetime.utcnow() + timedelta(days=application.term_months * 30)
            )
            
            application.status = 'approved'
            application.remarks = remarks
            
            # Create notification for user
            notification = Notifications(
                user_id=application.user_id,
                title="Loan Application Approved",
                message=f"Your {application.loan_type} loan application for ₱{application.amount:,.2f} has been approved.",
                notification_type="success"
            )
            
            db.session.add(new_loan)
            db.session.add(notification)
            
        elif action == 'reject':
            application.status = 'rejected'
            application.remarks = remarks
            
            # Create notification for user
            notification = Notifications(
                user_id=application.user_id,
                title="Loan Application Rejected",
                message=f"Your {application.loan_type} loan application for ₱{application.amount:,.2f} has been rejected. Remarks: {remarks}",
                notification_type="warning"
            )
            db.session.add(notification)
        
        try:
            db.session.commit()
            flash(f"Loan application {action}ed successfully!", "success")
        except Exception as e:
            db.session.rollback()
            flash("An error occurred while processing the loan application.", "danger")
        
        return redirect(url_for("admin_loans"))

    # USER ROUTES
    @app.route("/my-savings")
    @login_required
    def my_savings():
        user = Users.query.get(session["user_id"])
        if user and user.role == 'admin':
            return redirect(url_for("admin_dashboard"))
        
        savings = Savings.query.filter_by(user_id=session["user_id"]).first()
        transactions = Transactions.query.filter_by(
            user_id=session["user_id"]
        ).filter(
            Transactions.transaction_type.in_(['savings_deposit', 'savings_withdrawal'])
        ).order_by(Transactions.transaction_date.desc()).all()
        
        return render_template("/User/MySavings.html", 
                             savings=savings, 
                             transactions=transactions)

    @app.route("/my-loans")
    @login_required
    def my_loans():
        user = Users.query.get(session["user_id"])
        if user and user.role == 'admin':
            return redirect(url_for("admin_dashboard"))
        
        loans = Loans.query.filter_by(user_id=session["user_id"]).order_by(Loans.application_date.desc()).all()
        return render_template("/User/MyLoans.html", loans=loans)

    @app.route("/capital-shares")
    @login_required
    def capital_shares():
        user = Users.query.get(session["user_id"])
        if user and user.role == 'admin':
            return redirect(url_for("admin_dashboard"))
        
        shares = CapitalShares.query.filter_by(user_id=session["user_id"]).first()
        transactions = Transactions.query.filter_by(
            user_id=session["user_id"],
            transaction_type='share_purchase'
        ).order_by(Transactions.transaction_date.desc()).all()
        
        return render_template("/User/CapitalShares.html", 
                             shares=shares, 
                             transactions=transactions)

    # FIXED apply_for_loan ROUTE - ADDED NULL CHECKING
    @app.route("/apply-for-loan", methods=["GET", "POST"])
    @login_required
    def apply_for_loan():
        # Get user with proper error handling
        user = Users.query.get(session["user_id"])
        
        # Check if user exists - ADD THIS NULL CHECK
        if not user:
            flash("User not found. Please log in again.", "danger")
            session.clear()  # Clear invalid session
            return redirect(url_for("login"))
        
        # Check if user is admin - NOW THIS IS SAFE
        if user.role == 'admin':
            return redirect(url_for("admin_dashboard"))
        
        if request.method == "POST":
            loan_type = request.form["loan_type"]
            amount = float(request.form["amount"])
            purpose = request.form["purpose"]
            term_months = int(request.form["term_months"])
            
            new_application = LoanApplications(
                user_id=session["user_id"],
                loan_type=loan_type,
                amount=amount,
                purpose=purpose,
                term_months=term_months
            )
            
            notification = Notifications(
                user_id=session["user_id"],
                title="Loan Application Submitted",
                message=f"Your {loan_type} loan application for ₱{amount:,.2f} has been submitted and is under review.",
                notification_type="info"
            )
            
            try:
                db.session.add(new_application)
                db.session.add(notification)
                db.session.commit()
                flash("Loan application submitted successfully!", "success")
                return redirect(url_for("my_loans"))
            except Exception as e:
                db.session.rollback()
                flash("An error occurred while submitting your application.", "danger")
        
        return render_template("/User/ApplyForLoan.html")

    # ADD THE MISSING API ROUTE FOR LOAN APPLICATIONS
    @app.route("/api/loan-applications/apply", methods=["POST"])
    @login_required
    def api_apply_for_loan():
        """API endpoint to submit a new loan application"""
        try:
            print("API: /api/loan-applications/apply endpoint called")
            
            # Get current user with proper validation
            user = Users.query.get(session["user_id"])
            if not user:
                return jsonify({
                    "success": False,
                    "error": "User not found. Please log in again."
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

    @app.route("/api/update-profile", methods=["POST"])
    @login_required
    def api_update_profile():
        if "user_id" not in session:
            return jsonify({"error": "Unauthorized"}), 401
        
        try:
            data = request.get_json()
            user = Users.query.get(session["user_id"])
            
            if user:
                user.fullname = data.get('fullname', user.fullname)
                user.email = data.get('email', user.email)
                user.phone = data.get('phone', user.phone)
                user.address = data.get('address', user.address)
                
                db.session.commit()
                session["fullname"] = user.fullname
                
                return jsonify({
                    "success": True,
                    "message": "Profile updated successfully"
                })
            else:
                return jsonify({"error": "User not found"}), 404
                
        except Exception as e:
            db.session.rollback()
            return jsonify({"error": str(e)}), 500

    @app.route("/api/update-employment", methods=["POST"])
    @login_required
    def api_update_employment():
        if "user_id" not in session:
            return jsonify({"error": "Unauthorized"}), 401
        
        try:
            data = request.get_json()
            user_id = session["user_id"]
            
            # Get or create employment details
            employment = EmployeeDetails.query.filter_by(user_id=user_id).first()
            
            if not employment:
                # Create new employment record
                employment = EmployeeDetails(
                    user_id=user_id,
                    employee_id=generate_employee_id(),
                    department=data.get('department', ''),
                    position=data.get('position', ''),
                    employment_status=data.get('status', 'Active'),
                    monthly_salary=data.get('monthlySalary', 0.0)
                )
                
                # Handle date hired
                date_hired_str = data.get('dateHired', '')
                if date_hired_str:
                    try:
                        employment.date_hired = datetime.strptime(date_hired_str, '%Y-%m-%d').date()
                    except ValueError:
                        employment.date_hired = None
                
                db.session.add(employment)
            else:
                # Update existing employment record
                employment.department = data.get('department', employment.department)
                employment.position = data.get('position', employment.position)
                employment.employment_status = data.get('status', employment.employment_status)
                employment.monthly_salary = data.get('monthlySalary', employment.monthly_salary)
                
                # Handle date hired
                date_hired_str = data.get('dateHired', '')
                if date_hired_str:
                    try:
                        employment.date_hired = datetime.strptime(date_hired_str, '%Y-%m-%d').date()
                    except ValueError:
                        pass  # Keep existing date if new date is invalid
                
                employment.updated_date = datetime.utcnow()
            
            db.session.commit()
            
            return jsonify({
                "success": True,
                "message": "Employment information updated successfully"
            })
                
        except Exception as e:
            db.session.rollback()
            return jsonify({"error": str(e)}), 500

    @app.route("/api/change-password", methods=["POST"])
    @login_required
    def api_change_password():
        if "user_id" not in session:
            return jsonify({"error": "Unauthorized"}), 401
        
        try:
            data = request.get_json()
            user = Users.query.get(session["user_id"])
            
            if not user:
                return jsonify({"error": "User not found"}), 404
            
            # Verify current password
            current_password = data.get('current_password')
            if not current_password or not check_password_hash(user.password, current_password):
                return jsonify({"error": "Current password is incorrect"}), 400
            
            # Update to new password
            new_password = data.get('new_password')
            if new_password and len(new_password) >= 8:
                from werkzeug.security import generate_password_hash
                user.password = generate_password_hash(new_password)
                db.session.commit()
                
                return jsonify({
                    "success": True,
                    "message": "Password changed successfully"
                })
            else:
                return jsonify({"error": "New password must be at least 8 characters long"}), 400
                
        except Exception as e:
            db.session.rollback()
            return jsonify({"error": str(e)}), 500

    @app.route("/withdraw-funds", methods=["GET"])
    @login_required
    def withdraw_funds():
        user = Users.query.get(session["user_id"])
        if user and user.role == 'admin':
            return redirect(url_for("admin_dashboard"))
        return render_template("/User/WithdrawFunds.html")

  
    @app.route("/api/savings-data")
    @login_required
    def api_savings_data():
        if "user_id" not in session:
            return jsonify({"error": "Unauthorized"}), 401
        
        try:
            savings = Savings.query.filter_by(user_id=session["user_id"]).first()
            savings_balance = savings.balance if savings else 0.0
            
            recent_withdrawals = Transactions.query.filter_by(
                user_id=session["user_id"],
                transaction_type="savings_withdrawal"
            ).order_by(Transactions.transaction_date.desc()).limit(5).all()
            
            withdrawals_data = []
            for transaction in recent_withdrawals:
                withdrawals_data.append({
                    "id": transaction.id,
                    "amount": f"₱{abs(transaction.amount):,.2f}",
                    "method": "Bank Transfer",
                    "date": transaction.transaction_date.strftime("%Y-%m-%d"),
                    "reference": transaction.reference_number,
                    "status": "completed",
                    "statusIcon": "fas fa-check-circle",
                    "icon": "fas fa-university"
                })
            
            return jsonify({
                "success": True,
                "savings_balance": savings_balance,
                "recent_withdrawals": withdrawals_data
            })
            
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/deposit-funds", methods=["GET", "POST"])
    @login_required
    def deposit_funds():
        if "user_id" not in session:
            return redirect(url_for("login"))
        
        user = Users.query.get(session["user_id"])
        if user and user.role == 'admin':
            return redirect(url_for("admin_dashboard"))
        
        savings = Savings.query.filter_by(user_id=session["user_id"]).first()
        
        if request.method == "POST":
            amount = float(request.form["amount"])
            
            if not savings:
                savings = Savings(user_id=session["user_id"], balance=0.0)
                db.session.add(savings)
            
            savings.balance += amount
            savings.last_updated = datetime.utcnow()
            
            transaction = Transactions(
                user_id=session["user_id"],
                transaction_type="savings_deposit",
                amount=amount,
                description=f"Savings deposit - ₱{amount:,.2f}",
                reference_number=f"DP{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
            )
            
            notification = Notifications(
                user_id=session["user_id"],
                title="Deposit Processed",
                message=f"Your deposit of ₱{amount:,.2f} has been processed successfully.",
                notification_type="success"
            )
            
            try:
                db.session.add(transaction)
                db.session.add(notification)
                db.session.commit()
                flash("Deposit processed successfully!", "success")
                return redirect(url_for("my_savings"))
            except Exception as e:
                db.session.rollback()
                flash("An error occurred while processing deposit.", "danger")
        
        return render_template("/User/DepositFunds.html", savings=savings)

    @app.route("/api/loan-history")
    @login_required
    def api_loan_history():
        if "user_id" not in session:
            return jsonify({"error": "Unauthorized"}), 401
        
        try:
            # Get all loans for the user
            loans = Loans.query.filter_by(user_id=session["user_id"]).order_by(Loans.application_date.desc()).all()
            
            # Get loan payments from transactions
            payments = Transactions.query.filter_by(
                user_id=session["user_id"],
                transaction_type='loan_payment'
            ).order_by(Transactions.transaction_date.desc()).all()
            
            # Format loans data
            loans_data = []
            for loan in loans:
                loans_data.append({
                    "id": loan.id,
                    "loan_type": loan.loan_type,
                    "amount": float(loan.amount),
                    "balance": float(loan.balance),
                    "interest_rate": float(loan.interest_rate),
                    "term_months": loan.term_months,
                    "monthly_payment": float(loan.monthly_payment),
                    "status": loan.status,
                    "application_date": loan.application_date.isoformat() if loan.application_date else None,
                    "approval_date": loan.approval_date.isoformat() if loan.approval_date else None,
                    "due_date": loan.due_date.isoformat() if loan.due_date else None
                })
            
            # Format payments data
            payments_data = []
            for payment in payments:
                payments_data.append({
                    "id": payment.id,
                    "reference_number": payment.reference_number,
                    "amount": float(payment.amount),
                    "transaction_date": payment.transaction_date.isoformat() if payment.transaction_date else None,
                    "status": payment.status,
                    "description": payment.description
                })
            
            # Find active loan (first active or approved loan)
            active_loan = None
            for loan in loans:
                if loan.status in ['active', 'approved']:
                    active_loan = {
                        "id": loan.id,
                        "loan_type": loan.loan_type,
                        "amount": float(loan.amount),
                        "balance": float(loan.balance),
                        "interest_rate": float(loan.interest_rate),
                        "term_months": loan.term_months,
                        "monthly_payment": float(loan.monthly_payment),
                        "status": loan.status,
                        "application_date": loan.application_date.isoformat() if loan.application_date else None,
                        "approval_date": loan.approval_date.isoformat() if loan.approval_date else None,
                        "due_date": loan.due_date.isoformat() if loan.due_date else None
                    }
                    break
            
            return jsonify({
                "success": True,
                "active_loan": active_loan,
                "loans": loans_data,
                "payments": payments_data
            })
            
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/loan-history")
    @login_required
    def loan_history():
        if "user_id" not in session:
            return redirect(url_for("login"))
        
        user = Users.query.get(session["user_id"])
        if user and user.role == 'admin':
            return redirect(url_for("admin_dashboard"))
        
        loans = Loans.query.filter_by(user_id=session["user_id"]).order_by(Loans.application_date.desc()).all()
        transactions = Transactions.query.filter_by(
            user_id=session["user_id"],
            transaction_type='loan_payment'
        ).order_by(Transactions.transaction_date.desc()).all()
        
        return render_template("/User/LoanHistory.html", 
                             loans=loans, 
                             transactions=transactions)

    @app.route("/user-profile", methods=["GET", "POST"])
    @login_required
    def user_profile():
        if "user_id" not in session:
            return redirect(url_for("login"))
        
        user = Users.query.get(session["user_id"])
        if user and user.role == 'admin':
            return redirect(url_for("admin_dashboard"))
        
        employment = EmployeeDetails.query.filter_by(user_id=session["user_id"]).first()
        
        if request.method == "POST":
            user.fullname = request.form["fullname"]
            user.email = request.form["email"]
            user.phone = request.form["phone"]
            user.address = request.form["address"]
            
            try:
                db.session.commit()
                session["fullname"] = user.fullname
                flash("Profile updated successfully!", "success")
            except Exception as e:
                db.session.rollback()
                flash("An error occurred while updating profile.", "danger")
        
        # Get additional data for the profile
        savings = Savings.query.filter_by(user_id=session["user_id"]).first()
        total_loans = Loans.query.filter_by(user_id=session["user_id"]).count()
        
        # Calculate membership years
        membership_years = 0
        if user.date_joined:
            membership_years = (datetime.utcnow() - user.date_joined).days // 365
        
        # Prepare employment data for template
        employment_data = {
            'employeeId': employment.employee_id if employment else '',
            'department': employment.department if employment else '',
            'position': employment.position if employment else '',
            'dateHired': employment.date_hired.strftime('%Y-%m-%d') if employment and employment.date_hired else '',
            'status': employment.employment_status if employment else 'Active',
            'monthlySalary': employment.monthly_salary if employment else 0.0
        }
        
        # Prepare userData for the template
        user_data = {
            'name': user.fullname,
            'memberId': user.member_id,
            'status': 'Active',
            'dateJoined': user.date_joined.strftime('%Y-%m-%d') if user.date_joined else 'N/A',
            'totalLoans': total_loans,
            'totalSavings': savings.balance if savings else 0.0
        }
        
        return render_template("/User/UserProfile.html", 
                             user=user, 
                             userData=user_data,
                             employmentData=employment_data,
                             membershipYears=membership_years)

    @app.route("/api/notifications")
    @login_required
    def api_notifications():
        if "user_id" not in session:
            return jsonify({"error": "Unauthorized"}), 401
        
        notifications = Notifications.query.filter_by(user_id=session["user_id"])\
            .order_by(Notifications.created_date.desc())\
            .limit(10)\
            .all()
        
        notifications_data = [
            {
                "id": notif.id,
                "title": notif.title,
                "message": notif.message,
                "is_read": notif.is_read,
                "created_date": notif.created_date.strftime("%Y-%m-%d %H:%M"),
                "type": notif.notification_type
            }
            for notif in notifications
        ]
        
        return jsonify(notifications_data)

    @app.route("/api/mark-notification-read/<int:notification_id>", methods=["POST"])
    @login_required
    def mark_notification_read(notification_id):
        if "user_id" not in session:
            return jsonify({"error": "Unauthorized"}), 401
        
        notification = Notifications.query.filter_by(id=notification_id, user_id=session["user_id"]).first()
        if notification:
            notification.is_read = True
            db.session.commit()
            return jsonify({"success": True})
        
        return jsonify({"error": "Notification not found"}), 404

    @app.route("/api/mark-all-notifications-read", methods=["POST"])
    @login_required
    def mark_all_notifications_read():
        if "user_id" not in session:
            return jsonify({"error": "Unauthorized"}), 401
        
        notifications = Notifications.query.filter_by(user_id=session["user_id"], is_read=False).all()
        for notification in notifications:
            notification.is_read = True
        
        db.session.commit()
        return jsonify({"success": True})

    @app.route("/chatbot")
    @login_required
    def chatbot():
        user = Users.query.get(session["user_id"])
        if user and user.role == 'admin':
            return redirect(url_for("admin_dashboard"))
        return render_template("/User/Chatbot.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            username = request.form["username"]
            password = request.form["password"]

            user = Users.query.filter_by(username=username).first()

            if user and check_password_hash(user.password, password):
                session["user_id"] = user.id
                session["username"] = user.username
                session["fullname"] = user.fullname
                session["member_id"] = user.member_id
                session["role"] = user.role
                
                flash("Login successful!", "success")
                
                # Redirect based on role
                if user.role == 'admin':
                    return redirect(url_for("admin_dashboard"))
                else:
                    return redirect(url_for("user_dashboard"))
            else:
                flash("Invalid username or password!", "danger")
                return redirect(url_for("login"))

        return render_template("index.html")

    @app.route("/logout")
    def logout():
        session.clear()
        flash("You have been logged out successfully.", "info")
        return redirect("/login")

    # API ROUTES FOR MY LOANS
    @app.route("/api/my-loans")
    @login_required
    def api_my_loans():
        if "user_id" not in session:
            return jsonify({"error": "Unauthorized"}), 401
        
        try:
            # Get active loans (status: active, approved)
            active_loans = Loans.query.filter_by(
                user_id=session["user_id"]
            ).filter(
                Loans.status.in_(['active', 'approved'])
            ).order_by(Loans.application_date.desc()).all()
            
            # Get loan history (status: completed, paid, closed, rejected, cancelled)
            loan_history = Loans.query.filter_by(
                user_id=session["user_id"]
            ).filter(
                Loans.status.in_(['completed', 'paid', 'closed', 'rejected', 'cancelled'])
            ).order_by(Loans.application_date.desc()).all()
            
            # Format active loans
            active_loans_data = []
            for loan in active_loans:
                active_loans_data.append({
                    "id": loan.id,
                    "loan_type": loan.loan_type,
                    "amount": float(loan.amount),
                    "balance": float(loan.balance),
                    "interest_rate": float(loan.interest_rate),
                    "term_months": loan.term_months,
                    "monthly_payment": float(loan.monthly_payment),
                    "status": loan.status,
                    "application_date": loan.application_date.isoformat() if loan.application_date else None,
                    "approval_date": loan.approval_date.isoformat() if loan.approval_date else None,
                    "due_date": loan.due_date.isoformat() if loan.due_date else None
                })
            
            # Format loan history
            loan_history_data = []
            for loan in loan_history:
                loan_history_data.append({
                    "id": loan.id,
                    "loan_type": loan.loan_type,
                    "amount": float(loan.amount),
                    "balance": float(loan.balance),
                    "interest_rate": float(loan.interest_rate),
                    "term_months": loan.term_months,
                    "monthly_payment": float(loan.monthly_payment),
                    "status": loan.status,
                    "application_date": loan.application_date.isoformat() if loan.application_date else None,
                    "approval_date": loan.approval_date.isoformat() if loan.approval_date else None,
                    "due_date": loan.due_date.isoformat() if loan.due_date else None
                })
            
            return jsonify({
                "success": True,
                "active_loans": active_loans_data,
                "loan_history": loan_history_data
            })
            
        except Exception as e:
            return jsonify({"error": str(e)}), 500

  
    @app.route("/api/process-payment", methods=["POST"])
    @login_required
    def api_process_payment():
        if "user_id" not in session:
            return jsonify({"error": "Unauthorized"}), 401
        
        try:
            data = request.get_json()
            loan_id = data.get('loan_id')
            payment_method = data.get('payment_method')
            amount = data.get('amount')
            fee = data.get('fee')
            
            # Get the loan
            loan = Loans.query.filter_by(
                id=loan_id, 
                user_id=session["user_id"]
            ).first()
            
            if not loan:
                return jsonify({"error": "Loan not found"}), 404
            
            # Update loan balance (in a real app, you'd have more complex logic)
            # For demo purposes, we'll reduce the balance by the monthly payment
            payment_amount = loan.monthly_payment
            loan.balance -= payment_amount
            
            # If balance reaches zero, mark as paid
            if loan.balance <= 0:
                loan.balance = 0
                loan.status = 'paid'
            
            # Create transaction record
            transaction = Transactions(
                user_id=session["user_id"],
                transaction_type="loan_payment",
                amount=-payment_amount,  # Negative for payments
                description=f"Loan payment via {payment_method} - ₱{payment_amount:,.2f}",
                reference_number=f"LP{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
                status="completed"
            )
            
            # Create notification
            notification = Notifications(
                user_id=session["user_id"],
                title="Loan Payment Processed",
                message=f"Your loan payment of ₱{payment_amount:,.2f} has been processed successfully.",
                notification_type="success"
            )
            
            db.session.add(transaction)
            db.session.add(notification)
            db.session.commit()
            
            return jsonify({
                "success": True,
                "message": "Payment processed successfully",
                "new_balance": float(loan.balance)
            })
            
        except Exception as e:
            db.session.rollback()
            return jsonify({"error": str(e)}), 500

        