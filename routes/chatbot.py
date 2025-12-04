from flask import Blueprint, request, jsonify, session
from models import chatbot_model
from auth import login_required
from datetime import datetime

chatbot_bp = Blueprint('chatbot', __name__)

@chatbot_bp.route("/api/chatbot/message", methods=["POST"])
@login_required
def chatbot_message():
    """Handle chatbot messages - ONLY FROM TRAINED MODEL"""
    try:
        data = request.get_json()
        user_message = data.get('message', '').strip()
        
        if not user_message:
            return jsonify({
                "success": False,
                "error": "Empty message"
            }), 400
        
        # Get response ONLY from your trained model
        bot_response = chatbot_model.get_response(user_message)
        
        # Log the conversation (optional)
        log_conversation(session.get("user_id"), user_message, bot_response)
        
        return jsonify({
            "success": True,
            "response": bot_response,
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        print(f"Chatbot error: {e}")
        return jsonify({
            "success": False,
            "error": "Sorry, I'm having trouble responding right now.",
            "response": "Please try again later or contact support for assistance."
        }), 500

@chatbot_bp.route("/api/chatbot/quick-action", methods=["POST"])
@login_required
def chatbot_quick_action():
    """Handle quick action buttons - ONLY FROM TRAINED MODEL"""
    try:
        data = request.get_json()
        action = data.get('action', '')
        
        # Map quick actions to specific messages for your model
        action_messages = {
            'loan_apply': 'How to apply for a loan requirements process',
            'loan_balance': 'Check my current loan balance payment schedule',
            'savings_info': 'Savings account information interest rates',
            'withdraw_info': 'How to withdraw funds from savings',
            'contact_admin': 'Contact administrator support help',
            'account_help': 'Account issues problems login access'
        }
        
        message = action_messages.get(action, 'help')
        
        # Get response ONLY from your trained model
        bot_response = chatbot_model.get_response(message)
        
        return jsonify({
            "success": True,
            "response": bot_response,
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        print(f"Quick action error: {e}")
        return jsonify({
            "success": False,
            "error": "Action failed"
        }), 500

@chatbot_bp.route("/api/chatbot/model-status")
@login_required
def chatbot_model_status():
    """Check if model is loaded and working"""
    try:
        model_loaded = chatbot_model.model is not None
        vectorizer_loaded = chatbot_model.vectorizer is not None
        intents_loaded = chatbot_model.intents is not None
        
        return jsonify({
            "success": True,
            "model_loaded": model_loaded,
            "vectorizer_loaded": vectorizer_loaded,
            "intents_loaded": intents_loaded,
            "total_intents": len(chatbot_model.intents.get('intents', [])) if intents_loaded else 0
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

def log_conversation(user_id, user_message, bot_response):
    """Log chatbot conversations (optional)"""
    # You can implement conversation logging here
    print(f"User {user_id}: {user_message} -> Bot: {bot_response}")