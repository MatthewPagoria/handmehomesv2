"""
Billing Controller
==================

Flask controller for billing management including invoices,
payment methods, and billing history.
"""

from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash
from flask_login import login_required, current_user
import logging
from datetime import datetime, timedelta
from typing import Dict, Any

from ..models import db
from ..models.billing import Invoice, PaymentMethod, BillingAddress, InvoiceStatus
from ..models.subscription import Subscription
from ..services.stripe_service import stripe_service
from ..services.billing_service import billing_service

# Configure logging
logger = logging.getLogger(__name__)

# Create blueprint
billing_bp = Blueprint('billing', __name__, url_prefix='/billing')


# ============================================================================
# Invoice Management
# ============================================================================

@billing_bp.route('/invoices')
@login_required
def invoices():
    """Display user's invoices and billing history"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = 10
        
        # Get invoices from Stripe if available
        stripe_invoices = []
        if current_user.stripe_customer_id:
            try:
                stripe_invoices = stripe_service.list_invoices(
                    customer_id=current_user.stripe_customer_id,
                    limit=50
                )
            except Exception as e:
                logger.warning(f"⚠️ Could not load Stripe invoices for user {current_user.id}: {e}")
        
        # Format invoices for display
        invoices_data = []
        for inv in stripe_invoices:
            invoices_data.append({
                'id': inv.id,
                'number': inv.number,
                'amount_due': inv.amount_due / 100,
                'amount_paid': inv.amount_paid / 100,
                'subtotal': inv.subtotal / 100,
                'tax': inv.tax / 100 if inv.tax else 0,
                'status': inv.status,
                'created': datetime.fromtimestamp(inv.created),
                'due_date': datetime.fromtimestamp(inv.due_date) if inv.due_date else None,
                'paid_at': datetime.fromtimestamp(inv.status_transitions.paid_at) if inv.status_transitions.paid_at else None,
                'pdf_url': inv.invoice_pdf,
                'hosted_url': inv.hosted_invoice_url,
                'currency': inv.currency.upper(),
                'period_start': datetime.fromtimestamp(inv.period_start) if inv.period_start else None,
                'period_end': datetime.fromtimestamp(inv.period_end) if inv.period_end else None
            })
        
        # Sort by creation date (newest first)
        invoices_data.sort(key=lambda x: x['created'], reverse=True)
        
        # Manual pagination
        total_invoices = len(invoices_data)
        start_idx = (page - 1) * per_page
        end_idx = start_idx + per_page
        paginated_invoices = invoices_data[start_idx:end_idx]
        
        # Calculate pagination info
        has_prev = page > 1
        has_next = end_idx < total_invoices
        prev_num = page - 1 if has_prev else None
        next_num = page + 1 if has_next else None
        
        # Calculate billing summary
        total_paid = sum(inv['amount_paid'] for inv in invoices_data if inv['status'] == 'paid')
        total_outstanding = sum(inv['amount_due'] for inv in invoices_data if inv['status'] in ['open', 'past_due'])
        
        billing_summary = {
            'total_invoices': total_invoices,
            'total_paid': total_paid,
            'total_outstanding': total_outstanding,
            'next_payment_date': None  # Will be calculated from active subscription
        }
        
        # Get next payment date from subscription
        subscription = Subscription.get_user_subscription(current_user.id)
        if subscription and subscription.current_period_end:
            billing_summary['next_payment_date'] = subscription.current_period_end
        
        return render_template('billing/invoices.html',
                             invoices=paginated_invoices,
                             billing_summary=billing_summary,
                             pagination={
                                 'page': page,
                                 'per_page': per_page,
                                 'total': total_invoices,
                                 'has_prev': has_prev,
                                 'has_next': has_next,
                                 'prev_num': prev_num,
                                 'next_num': next_num
                             })
        
    except Exception as e:
        logger.error(f"❌ Error loading invoices for user {current_user.id}: {e}")
        flash('Error loading invoices. Please try again.', 'error')
        return redirect(url_for('subscription.dashboard'))


@billing_bp.route('/invoices/<invoice_id>')
@login_required
def invoice_detail(invoice_id):
    """Display detailed invoice information"""
    try:
        if not current_user.stripe_customer_id:
            flash('No billing information available.', 'info')
            return redirect(url_for('billing.invoices'))
        
        # Get invoice from Stripe
        invoice = stripe_service.get_invoice(invoice_id)
        
        # Verify invoice belongs to current user
        if invoice.customer != current_user.stripe_customer_id:
            flash('Invoice not found.', 'error')
            return redirect(url_for('billing.invoices'))
        
        # Format invoice data
        invoice_data = {
            'id': invoice.id,
            'number': invoice.number,
            'amount_due': invoice.amount_due / 100,
            'amount_paid': invoice.amount_paid / 100,
            'subtotal': invoice.subtotal / 100,
            'tax': invoice.tax / 100 if invoice.tax else 0,
            'total': invoice.total / 100,
            'status': invoice.status,
            'created': datetime.fromtimestamp(invoice.created),
            'due_date': datetime.fromtimestamp(invoice.due_date) if invoice.due_date else None,
            'paid_at': datetime.fromtimestamp(invoice.status_transitions.paid_at) if invoice.status_transitions.paid_at else None,
            'pdf_url': invoice.invoice_pdf,
            'hosted_url': invoice.hosted_invoice_url,
            'currency': invoice.currency.upper(),
            'period_start': datetime.fromtimestamp(invoice.period_start) if invoice.period_start else None,
            'period_end': datetime.fromtimestamp(invoice.period_end) if invoice.period_end else None,
            'description': invoice.description,
            'footer': invoice.footer,
            'customer_email': invoice.customer_email,
            'customer_name': invoice.customer_name
        }
        
        # Get line items
        line_items = []
        if hasattr(invoice, 'lines') and invoice.lines:
            for line in invoice.lines.data:
                line_items.append({
                    'description': line.description,
                    'amount': line.amount / 100,
                    'quantity': line.quantity,
                    'unit_amount': line.price.unit_amount / 100 if line.price else 0,
                    'period_start': datetime.fromtimestamp(line.period.start) if line.period else None,
                    'period_end': datetime.fromtimestamp(line.period.end) if line.period else None
                })
        
        invoice_data['line_items'] = line_items
        
        return render_template('billing/invoice_detail.html', invoice=invoice_data)
        
    except Exception as e:
        logger.error(f"❌ Error loading invoice {invoice_id} for user {current_user.id}: {e}")
        flash('Error loading invoice details. Please try again.', 'error')
        return redirect(url_for('billing.invoices'))


@billing_bp.route('/invoices/<invoice_id>/pay', methods=['POST'])
@login_required
def pay_invoice(invoice_id):
    """Pay an outstanding invoice"""
    try:
        data = request.get_json()
        payment_method_id = data.get('payment_method_id')
        
        if not current_user.stripe_customer_id:
            return jsonify({'success': False, 'error': 'No billing information available'})
        
        # Get invoice
        invoice = stripe_service.get_invoice(invoice_id)
        
        # Verify invoice belongs to current user
        if invoice.customer != current_user.stripe_customer_id:
            return jsonify({'success': False, 'error': 'Invoice not found'})
        
        # Process payment
        paid_invoice = stripe_service.pay_invoice(
            invoice_id=invoice_id,
            payment_method_id=payment_method_id
        )
        
        if paid_invoice.status == 'paid':
            return jsonify({
                'success': True,
                'message': 'Invoice paid successfully',
                'invoice_status': paid_invoice.status
            })
        else:
            return jsonify({
                'success': False,
                'error': f'Payment failed with status: {paid_invoice.status}'
            })
        
    except Exception as e:
        logger.error(f"❌ Error paying invoice {invoice_id} for user {current_user.id}: {e}")
        return jsonify({'success': False, 'error': 'Payment processing failed'})


@billing_bp.route('/invoices/<invoice_id>/download')
@login_required
def download_invoice(invoice_id):
    """Download invoice PDF"""
    try:
        if not current_user.stripe_customer_id:
            flash('No billing information available.', 'info')
            return redirect(url_for('billing.invoices'))
        
        # Get invoice from Stripe
        invoice = stripe_service.get_invoice(invoice_id)
        
        # Verify invoice belongs to current user
        if invoice.customer != current_user.stripe_customer_id:
            flash('Invoice not found.', 'error')
            return redirect(url_for('billing.invoices'))
        
        # Redirect to Stripe PDF URL
        if invoice.invoice_pdf:
            return redirect(invoice.invoice_pdf)
        else:
            flash('PDF not available for this invoice.', 'warning')
            return redirect(url_for('billing.invoice_detail', invoice_id=invoice_id))
        
    except Exception as e:
        logger.error(f"❌ Error downloading invoice {invoice_id} for user {current_user.id}: {e}")
        flash('Error downloading invoice. Please try again.', 'error')
        return redirect(url_for('billing.invoices'))


# ============================================================================
# Payment Methods Management
# ============================================================================

@billing_bp.route('/payment-methods')
@login_required
def payment_methods():
    """Manage payment methods"""
    try:
        payment_methods_data = []
        default_payment_method = None
        
        if current_user.stripe_customer_id:
            try:
                # Get customer to find default payment method
                customer = stripe_service.get_customer(current_user.stripe_customer_id)
                default_pm_id = None
                if hasattr(customer, 'invoice_settings') and customer.invoice_settings:
                    default_pm_id = customer.invoice_settings.default_payment_method
                
                # Get payment methods
                stripe_payment_methods = stripe_service.list_payment_methods(current_user.stripe_customer_id)
                
                for pm in stripe_payment_methods:
                    pm_data = {
                        'id': pm.id,
                        'type': pm.type,
                        'created': datetime.fromtimestamp(pm.created),
                        'is_default': pm.id == default_pm_id
                    }
                    
                    if pm.type == 'card':
                        pm_data.update({
                            'card_brand': pm.card.brand,
                            'card_last4': pm.card.last4,
                            'card_exp_month': pm.card.exp_month,
                            'card_exp_year': pm.card.exp_year,
                            'card_country': pm.card.country,
                            'display_name': f"{pm.card.brand.title()} ending in {pm.card.last4}"
                        })
                    
                    payment_methods_data.append(pm_data)
                    
                    if pm.id == default_pm_id:
                        default_payment_method = pm_data
                
            except Exception as e:
                logger.warning(f"⚠️ Could not load payment methods for user {current_user.id}: {e}")
        
        return render_template('billing/payment_methods.html',
                             payment_methods=payment_methods_data,
                             default_payment_method=default_payment_method,
                             stripe_publishable_key=stripe_service.get_publishable_key())
        
    except Exception as e:
        logger.error(f"❌ Error loading payment methods for user {current_user.id}: {e}")
        flash('Error loading payment methods. Please try again.', 'error')
        return redirect(url_for('subscription.dashboard'))


@billing_bp.route('/payment-methods/add', methods=['GET', 'POST'])
@login_required
def add_payment_method():
    """Add new payment method"""
    try:
        if request.method == 'GET':
            # Display add payment method form
            return render_template('billing/add_payment_method.html',
                                 stripe_publishable_key=stripe_service.get_publishable_key())
        
        # POST - Process payment method addition
        data = request.get_json()
        payment_method_id = data.get('payment_method_id')
        set_as_default = data.get('set_as_default', False)
        
        if not payment_method_id:
            return jsonify({'success': False, 'error': 'Payment method ID required'})
        
        # Ensure user has Stripe customer
        if not current_user.stripe_customer_id:
            customer = stripe_service.create_customer(current_user)
            current_user.stripe_customer_id = customer.id
            db.session.commit()
        
        # Attach payment method
        payment_method = stripe_service.attach_payment_method(
            payment_method_id=payment_method_id,
            customer_id=current_user.stripe_customer_id
        )
        
        # Set as default if requested or if it's the first payment method
        existing_methods = stripe_service.list_payment_methods(current_user.stripe_customer_id)
        if set_as_default or len(existing_methods) == 1:
            stripe_service.set_default_payment_method(
                customer_id=current_user.stripe_customer_id,
                payment_method_id=payment_method_id
            )
        
        return jsonify({
            'success': True,
            'message': 'Payment method added successfully',
            'payment_method': {
                'id': payment_method.id,
                'type': payment_method.type,
                'card': {
                    'brand': payment_method.card.brand,
                    'last4': payment_method.card.last4
                } if payment_method.type == 'card' else None
            }
        })
        
    except Exception as e:
        logger.error(f"❌ Error adding payment method for user {current_user.id}: {e}")
        if request.method == 'POST':
            return jsonify({'success': False, 'error': 'Error adding payment method'})
        else:
            flash('Error loading payment method form. Please try again.', 'error')
            return redirect(url_for('billing.payment_methods'))


@billing_bp.route('/payment-methods/<payment_method_id>/set-default', methods=['POST'])
@login_required
def set_default_payment_method(payment_method_id):
    """Set payment method as default"""
    try:
        if not current_user.stripe_customer_id:
            return jsonify({'success': False, 'error': 'No customer ID available'})
        
        # Set as default
        stripe_service.set_default_payment_method(
            customer_id=current_user.stripe_customer_id,
            payment_method_id=payment_method_id
        )
        
        return jsonify({
            'success': True,
            'message': 'Default payment method updated'
        })
        
    except Exception as e:
        logger.error(f"❌ Error setting default payment method for user {current_user.id}: {e}")
        return jsonify({'success': False, 'error': 'Error updating default payment method'})


@billing_bp.route('/payment-methods/<payment_method_id>/remove', methods=['POST'])
@login_required
def remove_payment_method(payment_method_id):
    """Remove payment method"""
    try:
        # Check if this is the default payment method
        customer = stripe_service.get_customer(current_user.stripe_customer_id)
        is_default = (hasattr(customer, 'invoice_settings') and 
                     customer.invoice_settings and 
                     customer.invoice_settings.default_payment_method == payment_method_id)
        
        # Don't allow removal of default payment method if there are active subscriptions
        if is_default:
            active_subscription = Subscription.get_user_subscription(current_user.id)
            if active_subscription and active_subscription.plan_id != 'free':
                return jsonify({
                    'success': False,
                    'error': 'Cannot remove default payment method with active subscription'
                })
        
        # Detach payment method
        stripe_service.detach_payment_method(payment_method_id)
        
        return jsonify({
            'success': True,
            'message': 'Payment method removed successfully'
        })
        
    except Exception as e:
        logger.error(f"❌ Error removing payment method {payment_method_id} for user {current_user.id}: {e}")
        return jsonify({'success': False, 'error': 'Error removing payment method'})


# ============================================================================
# Billing Address Management
# ============================================================================

@billing_bp.route('/address')
@login_required
def billing_address():
    """Manage billing address"""
    try:
        # Get existing billing address
        address = BillingAddress.get_user_address(current_user.id)
        
        # Also get Stripe customer billing details if available
        stripe_address = None
        if current_user.stripe_customer_id:
            try:
                customer = stripe_service.get_customer(current_user.stripe_customer_id)
                if hasattr(customer, 'address') and customer.address:
                    stripe_address = {
                        'line1': customer.address.line1,
                        'line2': customer.address.line2,
                        'city': customer.address.city,
                        'state': customer.address.state,
                        'postal_code': customer.address.postal_code,
                        'country': customer.address.country
                    }
            except Exception as e:
                logger.warning(f"⚠️ Could not load Stripe address for user {current_user.id}: {e}")
        
        return render_template('billing/address.html',
                             address=address.to_dict() if address else None,
                             stripe_address=stripe_address)
        
    except Exception as e:
        logger.error(f"❌ Error loading billing address for user {current_user.id}: {e}")
        flash('Error loading billing address. Please try again.', 'error')
        return redirect(url_for('subscription.dashboard'))


@billing_bp.route('/address', methods=['POST'])
@login_required
def update_billing_address():
    """Update billing address"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['line1', 'city', 'postal_code', 'country']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'success': False, 'error': f'{field} is required'})
        
        # Get or create billing address
        address = BillingAddress.get_user_address(current_user.id)
        
        if address:
            # Update existing address
            address.line1 = data['line1']
            address.line2 = data.get('line2', '')
            address.city = data['city']
            address.state = data.get('state', '')
            address.postal_code = data['postal_code']
            address.country = data['country']
            address.name = data.get('name', current_user.name)
            address.company = data.get('company', '')
            address.phone = data.get('phone', '')
            address.email = data.get('email', current_user.email)
        else:
            # Create new address
            address = BillingAddress.create_address(
                user_id=current_user.id,
                line1=data['line1'],
                line2=data.get('line2', ''),
                city=data['city'],
                state=data.get('state', ''),
                postal_code=data['postal_code'],
                country=data['country'],
                name=data.get('name', current_user.name),
                company=data.get('company', ''),
                phone=data.get('phone', ''),
                email=data.get('email', current_user.email)
            )
        
        # Update Stripe customer if exists
        if current_user.stripe_customer_id:
            try:
                stripe_service.update_customer(
                    customer_id=current_user.stripe_customer_id,
                    address={
                        'line1': data['line1'],
                        'line2': data.get('line2'),
                        'city': data['city'],
                        'state': data.get('state'),
                        'postal_code': data['postal_code'],
                        'country': data['country']
                    },
                    name=data.get('name', current_user.name),
                    phone=data.get('phone')
                )
            except Exception as e:
                logger.warning(f"⚠️ Could not update Stripe customer address for user {current_user.id}: {e}")
        
        return jsonify({
            'success': True,
            'message': 'Billing address updated successfully',
            'address': address.to_dict()
        })
        
    except Exception as e:
        logger.error(f"❌ Error updating billing address for user {current_user.id}: {e}")
        return jsonify({'success': False, 'error': 'Error updating billing address'})


# ============================================================================
# Billing History and Reports
# ============================================================================

@billing_bp.route('/history')
@login_required
def billing_history():
    """Display comprehensive billing history"""
    try:
        # Get date range from request
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        if start_date:
            start_date = datetime.fromisoformat(start_date)
        else:
            start_date = datetime.utcnow() - timedelta(days=365)  # Last year
        
        if end_date:
            end_date = datetime.fromisoformat(end_date)
        else:
            end_date = datetime.utcnow()
        
        # Get invoices from Stripe
        all_invoices = []
        if current_user.stripe_customer_id:
            try:
                stripe_invoices = stripe_service.list_invoices(
                    customer_id=current_user.stripe_customer_id,
                    limit=100
                )
                
                for inv in stripe_invoices:
                    invoice_date = datetime.fromtimestamp(inv.created)
                    if start_date <= invoice_date <= end_date:
                        all_invoices.append({
                            'id': inv.id,
                            'number': inv.number,
                            'amount': inv.total / 100,
                            'amount_paid': inv.amount_paid / 100,
                            'status': inv.status,
                            'date': invoice_date,
                            'type': 'invoice'
                        })
            except Exception as e:
                logger.warning(f"⚠️ Could not load billing history for user {current_user.id}: {e}")
        
        # Sort by date (newest first)
        all_invoices.sort(key=lambda x: x['date'], reverse=True)
        
        # Calculate summary statistics
        total_paid = sum(item['amount_paid'] for item in all_invoices if item['status'] == 'paid')
        total_invoices = len(all_invoices)
        paid_invoices = len([item for item in all_invoices if item['status'] == 'paid'])
        
        billing_stats = {
            'total_paid': total_paid,
            'total_invoices': total_invoices,
            'paid_invoices': paid_invoices,
            'payment_success_rate': (paid_invoices / total_invoices * 100) if total_invoices > 0 else 0
        }
        
        return render_template('billing/history.html',
                             billing_history=all_invoices,
                             billing_stats=billing_stats,
                             start_date=start_date.isoformat(),
                             end_date=end_date.isoformat())
        
    except Exception as e:
        logger.error(f"❌ Error loading billing history for user {current_user.id}: {e}")
        flash('Error loading billing history. Please try again.', 'error')
        return redirect(url_for('billing.invoices'))


# ============================================================================
# Error Handlers
# ============================================================================

@billing_bp.errorhandler(404)
def not_found(error):
    """Handle 404 errors in billing routes"""
    return render_template('billing/404.html'), 404


@billing_bp.errorhandler(500)
def internal_error(error):
    """Handle 500 errors in billing routes"""
    logger.error(f"❌ Internal error in billing routes: {error}")
    return render_template('billing/500.html'), 500
