from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from models import db, Users, Savings, Loans, CapitalShares, EmployeeDetails, Transactions, Notifications, LoanApplications
from models import get_user_dashboard_data, generate_employee_id
from auth import login_required

user_bp = Blueprint('user', __name__)

@user_bp.route("/dashboard")
@login_required
def dashboard():
    user = Users.query.get(session["user_id"])
    
    if user.role == 'admin':
        return redirect(url_for("admin.admin_dashboard"))
    else:
        return redirect(url_for("user.user_dashboard"))

@user_bp.route("/user-dashboard")
@login_required
def user_dashboard():
    user = Users.query.get(session["user_id"])
    if user.role == 'admin':
        return redirect(url_for("admin.admin_dashboard"))
    
    user_data = get_user_dashboard_data(session["user_id"])
    return render_template("/User/UserDashboard.html", **user_data)

@user_bp.route("/my-savings")
@login_required
def my_savings():
    user = Users.query.get(session["user_id"])
    if user.role == 'admin':
        return redirect(url_for("admin.admin_dashboard"))
    
    savings = Savings.query.filter_by(user_id=session["user_id"]).first()
    transactions = Transactions.query.filter_by(
        user_id=session["user_id"]
    ).filter(
        Transactions.transaction_type.in_(['savings_deposit', 'savings_withdrawal'])
    ).order_by(Transactions.transaction_date.desc()).all()
    
    return render_template("/User/MySavings.html", 
                         savings=savings, 
                         transactions=transactions)

@user_bp.route("/my-loans")
@login_required
def my_loans():
    user = Users.query.get(session["user_id"])
    if user.role == 'admin':
        return redirect(url_for("admin.admin_dashboard"))
    
    loans = Loans.query.filter_by(user_id=session["user_id"]).order_by(Loans.application_date.desc()).all()
    return render_template("/User/MyLoans.html", loans=loans)

@user_bp.route("/capital-shares")
@login_required
def capital_shares():
    user = Users.query.get(session["user_id"])
    if user.role == 'admin':
        return redirect(url_for("admin.admin_dashboard"))
    
    shares = CapitalShares.query.filter_by(user_id=session["user_id"]).first()
    transactions = Transactions.query.filter_by(
        user_id=session["user_id"],
        transaction_type='share_purchase'
    ).order_by(Transactions.transaction_date.desc()).all()
    
    return render_template("/User/CapitalShares.html", 
                         shares=shares, 
                         transactions=transactions)

@user_bp.route("/apply-for-loan", methods=["GET", "POST"])
@login_required
def apply_for_loan():
    # Get user from session with proper error handling
    user = Users.query.get(session["user_id"])
    
    # Check if user exists
    if not user:
        flash("User not found. Please log in again.", "danger")
        return redirect(url_for("auth.login"))
    
    # Check if user is admin and redirect if necessary
    if user.role == 'admin':
        return redirect(url_for("admin.admin_dashboard"))
    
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
            return redirect(url_for("user.my_loans"))
        except Exception as e:
            db.session.rollback()
            flash("An error occurred while submitting your application.", "danger")
    
    return render_template("/User/ApplyForLoan.html")

@user_bp.route("/deposit-funds", methods=["GET", "POST"])
@login_required
def deposit_funds():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
    
    user = Users.query.get(session["user_id"])
    if user.role == 'admin':
        return redirect(url_for("admin.admin_dashboard"))
    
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
            return redirect(url_for("user.my_savings"))
        except Exception as e:
            db.session.rollback()
            flash("An error occurred while processing deposit.", "danger")
    
    return render_template("/User/DepositFunds.html", savings=savings)

@user_bp.route("/loan-history")
@login_required
def loan_history():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
    
    user = Users.query.get(session["user_id"])
    if user.role == 'admin':
        return redirect(url_for("admin.admin_dashboard"))
    
    loans = Loans.query.filter_by(user_id=session["user_id"]).order_by(Loans.application_date.desc()).all()
    transactions = Transactions.query.filter_by(
        user_id=session["user_id"],
        transaction_type='loan_payment'
    ).order_by(Transactions.transaction_date.desc()).all()
    
    return render_template("/User/LoanHistory.html", 
                         loans=loans, 
                         transactions=transactions)

@user_bp.route("/user-profile", methods=["GET", "POST"])
@login_required
def user_profile():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
    
    user = Users.query.get(session["user_id"])
    if user.role == 'admin':
        return redirect(url_for("admin.admin_dashboard"))
    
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

@user_bp.route("/withdraw-funds", methods=["GET"])
@login_required
def withdraw_funds():
    user = Users.query.get(session["user_id"])
    if user.role == 'admin':
        return redirect(url_for("admin.admin_dashboard"))
    return render_template("/User/WithdrawFunds.html")

@user_bp.route("/chatbot")
@login_required
def chatbot():
    user = Users.query.get(session["user_id"])
    if user.role == 'admin':
        return redirect(url_for("admin.admin_dashboard"))
    return render_template("/User/Chatbot.html")