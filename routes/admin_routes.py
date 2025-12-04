from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from datetime import datetime, timedelta
from models import db, Users, Savings, Loans, CapitalShares, EmployeeDetails, Transactions, Notifications, LoanApplications
from models import get_admin_dashboard_data, generate_member_id, generate_employee_id, create_sample_data
from auth import login_required, admin_required

admin_bp = Blueprint('admin', __name__)

@admin_bp.route("/admin-dashboard")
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
        return redirect(url_for("auth.home"))

@admin_bp.route("/DashboardOverview")
@admin_required
def dashboardover():
    return render_template("/Admin/DashboardOverview.html")

@admin_bp.route("/LoanManagement")
@admin_required
def loans():
    return render_template("/Admin/LoanManagement.html")

@admin_bp.route("/MembersManagement")
@admin_required
def members():
    return render_template("/Admin/MembersManagement.html")

@admin_bp.route("/ReportsAnalytics")
@admin_required
def reports():
    return render_template("/Admin/ReportsAnalytics.html")

@admin_bp.route("/SavingsCapital")
@admin_required
def savings():
    return render_template("/Admin/SavingsCapital.html")

@admin_bp.route("/Settings")
@admin_required
def settings():
    return render_template("/Admin/Settings.html")

@admin_bp.route("/admin/members")
@admin_required
def admin_members():
    """Admin page to manage members"""
    users = Users.query.filter_by(role='user').all()
    return render_template("/Admin/Members.html", users=users)

@admin_bp.route("/admin/add-member", methods=["GET", "POST"])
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
            return redirect(url_for("admin.admin_add_member"))
        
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
            return redirect(url_for("admin.admin_members"))
        except Exception as e:
            db.session.rollback()
            flash("An error occurred while adding member. Please try again.", "danger")
            return redirect(url_for("admin.admin_add_member"))
    
    return render_template("/Admin/AddMember.html")

@admin_bp.route("/admin/edit-member/<int:user_id>", methods=["GET", "POST"])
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
            return redirect(url_for("admin.admin_members"))
        except Exception as e:
            db.session.rollback()
            flash("An error occurred while updating member.", "danger")
    
    return render_template("/Admin/EditMember.html", user=user)

@admin_bp.route("/admin/delete-member/<int:user_id>", methods=["POST"])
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
    
    return redirect(url_for("admin.admin_members"))

@admin_bp.route("/admin/loans")
@admin_required
def admin_loans():
    """Admin page to manage loans"""
    loans = Loans.query.all()
    loan_applications = LoanApplications.query.all()
    return render_template("/Admin/Loans.html", loans=loans, loan_applications=loan_applications)

@admin_bp.route("/admin/process-loan/<int:application_id>", methods=["POST"])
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
    
    return redirect(url_for("admin.admin_loans"))