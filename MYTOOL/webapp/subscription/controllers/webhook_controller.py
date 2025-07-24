"""
Webhook Controller
=================

Flask controller for handling Stripe webhooks and other external service webhooks.
"""

from flask import Blueprint, request, jsonify
import os
import logging
from typing import Dict, Any

from ..services.stripe_service import stripe_service

# Configure logging
logger = logging.getLogger(__name__)

# Create blueprint
webhook_bp = Blueprint('webhooks', __name__, url_prefix='/webhooks')

# Get webhook endpoint secret from environment
STRIPE_WEBHOOK_SECRET = os.getenv('STRIPE_WEBHOOK_SECRET')


# ============================================================================
# Stripe Webhooks
# ============================================================================

@webhook_bp.route('/stripe', methods=['POST'])
def handle_stripe_webhook():
    """
    Handle incoming Stripe webhooks.
    
    This endpoint receives and processes webhook events from Stripe,
    including subscription updates, payment events, and customer changes.
    """
    try:
        # Get the request payload and signature
        payload = request.data
        sig_header = request.headers.get('Stripe-Signature')
        
        if not sig_header:
            logger.error("❌ Missing Stripe signature header")
            return jsonify({'error': 'Missing signature'}), 400
        
        # Verify webhook signature and construct event
        try:
            event = stripe_service.verify_webhook_signature(
                payload=payload,
                signature=sig_header,
                endpoint_secret=STRIPE_WEBHOOK_SECRET or ''
            )
        except ValueError as e:
            logger.error(f"❌ Invalid webhook payload: {e}")
            return jsonify({'error': 'Invalid payload'}), 400
        except Exception as e:
            logger.error(f"❌ Invalid webhook signature: {e}")
            return jsonify({'error': 'Invalid signature'}), 400
        
        # Log the webhook event
        logger.info(f"🔔 Received Stripe webhook: {event['type']} (ID: {event['id']})")
        
        # Process the webhook event
        result = stripe_service.handle_webhook_event(event)
        
        # Return appropriate response
        if result.get('status') == 'error':
            logger.error(f"❌ Error processing webhook {event['id']}: {result.get('error')}")
            return jsonify({'error': 'Processing failed'}), 500
        elif result.get('status') == 'unhandled':
            logger.info(f"📝 Unhandled webhook event type: {event['type']}")
            return jsonify({'status': 'unhandled'}), 200
        else:
            logger.info(f"✅ Successfully processed webhook {event['id']}")
            return jsonify({'status': 'success'}), 200
    
    except Exception as e:
        logger.error(f"❌ Unexpected error handling Stripe webhook: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@webhook_bp.route('/stripe/test', methods=['POST'])
def test_stripe_webhook():
    """
    Test endpoint for webhook connectivity.
    
    This endpoint can be used to test webhook connectivity
    and verify that the webhook handling system is working.
    """
    try:
        logger.info("🧪 Received test webhook request")
        
        # Check if we have test data
        test_data = request.get_json()
        
        if test_data and test_data.get('test') == 'webhook_connectivity':
            logger.info("✅ Webhook connectivity test successful")
            return jsonify({
                'status': 'success',
                'message': 'Webhook endpoint is reachable',
                'timestamp': str(request.headers.get('X-Timestamp', 'unknown'))
            }), 200
        
        # Generic test response
        return jsonify({
            'status': 'success',
            'message': 'Test webhook received',
            'headers': dict(request.headers),
            'data': test_data
        }), 200
    
    except Exception as e:
        logger.error(f"❌ Error in test webhook: {e}")
        return jsonify({'error': 'Test webhook failed'}), 500


# ============================================================================
# Webhook Status and Health Checks
# ============================================================================

@webhook_bp.route('/status')
def webhook_status():
    """
    Get webhook system status and health information.
    """
    try:
        # Check webhook configuration
        status = {
            'webhook_system': 'operational',
            'stripe_webhook_secret_configured': bool(STRIPE_WEBHOOK_SECRET),
            'supported_events': [
                'customer.subscription.created',
                'customer.subscription.updated',
                'customer.subscription.deleted',
                'invoice.payment_succeeded',
                'invoice.payment_failed',
                'customer.created',
                'customer.updated',
                'payment_method.attached',
                'payment_method.detached'
            ],
            'endpoint_url': request.url_root + 'webhooks/stripe',
            'last_check': 'operational'
        }
        
        return jsonify(status), 200
    
    except Exception as e:
        logger.error(f"❌ Error getting webhook status: {e}")
        return jsonify({'error': 'Status check failed'}), 500


@webhook_bp.route('/health')
def webhook_health():
    """Simple health check for webhook endpoints"""
    return jsonify({
        'status': 'healthy',
        'service': 'webhooks',
        'timestamp': request.headers.get('X-Timestamp', 'unknown')
    }), 200


# ============================================================================
# Webhook Event Logging and Debugging
# ============================================================================

@webhook_bp.route('/stripe/events')
def list_recent_events():
    """
    List recent webhook events for debugging purposes.
    
    Note: This endpoint should be secured in production.
    """
    try:
        # This would typically query a webhook events log
        # For now, return a placeholder response
        
        recent_events = [
            {
                'id': 'evt_test_webhook',
                'type': 'customer.subscription.updated',
                'created': '2024-01-01T00:00:00Z',
                'processed': True,
                'status': 'success'
            }
        ]
        
        return jsonify({
            'events': recent_events,
            'total': len(recent_events)
        }), 200
    
    except Exception as e:
        logger.error(f"❌ Error listing webhook events: {e}")
        return jsonify({'error': 'Failed to list events'}), 500


# ============================================================================
# Webhook Configuration Helpers
# ============================================================================

@webhook_bp.route('/stripe/config')
def get_webhook_config():
    """
    Get webhook configuration information for setup.
    
    This endpoint provides the information needed to configure
    webhooks in the Stripe dashboard.
    """
    try:
        config = {
            'webhook_url': request.url_root + 'webhooks/stripe',
            'test_webhook_url': request.url_root + 'webhooks/stripe/test',
            'required_events': [
                'customer.subscription.created',
                'customer.subscription.updated',
                'customer.subscription.deleted',
                'invoice.payment_succeeded',
                'invoice.payment_failed',
                'customer.created',
                'customer.updated',
                'payment_method.attached',
                'payment_method.detached'
            ],
            'api_version': '2023-10-16',  # Latest Stripe API version
            'setup_instructions': {
                'step_1': 'Go to Stripe Dashboard > Developers > Webhooks',
                'step_2': f'Add endpoint: {request.url_root}webhooks/stripe',
                'step_3': 'Select the required events listed above',
                'step_4': 'Copy the webhook signing secret to your environment variables',
                'step_5': 'Test the webhook using the test endpoint'
            }
        }
        
        return jsonify(config), 200
    
    except Exception as e:
        logger.error(f"❌ Error getting webhook config: {e}")
        return jsonify({'error': 'Config retrieval failed'}), 500


# ============================================================================
# Generic Webhook Handlers (for future expansion)
# ============================================================================

@webhook_bp.route('/generic/<service>', methods=['POST'])
def handle_generic_webhook(service):
    """
    Generic webhook handler for other services.
    
    This can be used to handle webhooks from other services
    like payment processors, analytics platforms, etc.
    """
    try:
        logger.info(f"🔔 Received webhook from service: {service}")
        
        # Get webhook data
        webhook_data = request.get_json()
        
        # Log the webhook for debugging
        logger.info(f"📝 Webhook data from {service}: {webhook_data}")
        
        # Process based on service
        if service == 'analytics':
            # Handle analytics webhooks
            return _handle_analytics_webhook(webhook_data)
        elif service == 'email':
            # Handle email service webhooks
            return _handle_email_webhook(webhook_data)
        else:
            logger.warning(f"⚠️ Unknown webhook service: {service}")
            return jsonify({'status': 'unknown_service'}), 400
    
    except Exception as e:
        logger.error(f"❌ Error handling webhook from {service}: {e}")
        return jsonify({'error': 'Webhook processing failed'}), 500


def _handle_analytics_webhook(data: Dict[str, Any]) -> tuple:
    """Handle analytics service webhooks"""
    try:
        # Process analytics webhook
        event_type = data.get('type', 'unknown')
        
        logger.info(f"📊 Processing analytics webhook: {event_type}")
        
        # Add analytics webhook processing logic here
        
        return jsonify({'status': 'processed', 'type': event_type}), 200
    
    except Exception as e:
        logger.error(f"❌ Error processing analytics webhook: {e}")
        return jsonify({'error': 'Analytics webhook failed'}), 500


def _handle_email_webhook(data: Dict[str, Any]) -> tuple:
    """Handle email service webhooks"""
    try:
        # Process email webhook
        event_type = data.get('type', 'unknown')
        
        logger.info(f"📧 Processing email webhook: {event_type}")
        
        # Add email webhook processing logic here
        
        return jsonify({'status': 'processed', 'type': event_type}), 200
    
    except Exception as e:
        logger.error(f"❌ Error processing email webhook: {e}")
        return jsonify({'error': 'Email webhook failed'}), 500


# ============================================================================
# Error Handlers
# ============================================================================

@webhook_bp.errorhandler(400)
def bad_request(error):
    """Handle bad request errors in webhook routes"""
    logger.error(f"❌ Bad request in webhook: {error}")
    return jsonify({'error': 'Bad request'}), 400


@webhook_bp.errorhandler(500)
def internal_error(error):
    """Handle internal errors in webhook routes"""
    logger.error(f"❌ Internal error in webhook routes: {error}")
    return jsonify({'error': 'Internal server error'}), 500


# ============================================================================
# Webhook Middleware (if needed)
# ============================================================================

@webhook_bp.before_request
def log_webhook_request():
    """Log all incoming webhook requests for debugging"""
    logger.debug(f"🔔 Webhook request: {request.method} {request.path}")
    logger.debug(f"📝 Headers: {dict(request.headers)}")
    
    # Don't log sensitive data in production
    if request.path.endswith('/test') or os.getenv('FLASK_ENV') == 'development':
        logger.debug(f"📄 Data: {request.get_data(as_text=True)[:500]}...")


@webhook_bp.after_request
def log_webhook_response(response):
    """Log webhook response for debugging"""
    logger.debug(f"📤 Webhook response: {response.status_code}")
    return response
