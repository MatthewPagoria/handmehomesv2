"""
Billing and Payment Models
=========================

Comprehensive models for managing billing, invoices, payment methods,
and billing addresses.
"""

from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, ForeignKey, Enum, Numeric
from sqlalchemy.orm import relationship
from . import db
import json
from typing import Dict, List, Optional, Any
import enum


class InvoiceStatus(enum.Enum):
    """Invoice status enumeration"""
    DRAFT = "draft"
    OPEN = "open"
    PAID = "paid"
    VOID = "void"
    UNCOLLECTIBLE = "uncollectible"


class PaymentMethodType(enum.Enum):
    """Payment method type enumeration"""
    CARD = "card"
    BANK_ACCOUNT = "us_bank_account"
    PAYPAL = "paypal"
    APPLE_PAY = "apple_pay"
    GOOGLE_PAY = "google_pay"


class Invoice(db.Model):
    """
    Invoice model for managing billing invoices.
    
    This model tracks all billing information including:
    - Stripe invoice integration
    - Line items and charges
    - Payment status and history
    - Tax calculations and discounts
    """
    
    __tablename__ = 'invoices'
    
    # Primary key
    id = Column(Integer, primary_key=True)
    
    # User relationship
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    
    # Stripe integration
    stripe_invoice_id = Column(String(255), unique=True, nullable=True, index=True)
    stripe_customer_id = Column(String(255), nullable=True, index=True)
    stripe_subscription_id = Column(String(255), nullable=True)
    stripe_payment_intent_id = Column(String(255), nullable=True)
    
    # Invoice details
    invoice_number = Column(String(100), unique=True, nullable=True, index=True)
    status = Column(Enum(InvoiceStatus), default=InvoiceStatus.DRAFT, nullable=False)
    
    # Amounts and pricing
    subtotal = Column(Numeric(10, 2), nullable=False, default=0.00)
    tax_amount = Column(Numeric(10, 2), nullable=False, default=0.00)
    discount_amount = Column(Numeric(10, 2), nullable=False, default=0.00)
    total_amount = Column(Numeric(10, 2), nullable=False, default=0.00)
    amount_paid = Column(Numeric(10, 2), nullable=False, default=0.00)
    amount_due = Column(Numeric(10, 2), nullable=False, default=0.00)
    currency = Column(String(3), default='usd', nullable=False)
    
    # Billing period
    period_start = Column(DateTime, nullable=True)
    period_end = Column(DateTime, nullable=True)
    
    # Important dates
    invoice_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    due_date = Column(DateTime, nullable=True)
    paid_at = Column(DateTime, nullable=True)
    voided_at = Column(DateTime, nullable=True)
    
    # Customer information
    customer_email = Column(String(255), nullable=True)
    customer_name = Column(String(255), nullable=True)
    
    # Payment information
    payment_method_id = Column(Integer, ForeignKey('payment_methods.id'), nullable=True)
    auto_advance = Column(Boolean, default=True, nullable=False)
    
    # Additional details
    description = Column(Text, nullable=True)
    footer = Column(Text, nullable=True)
    memo = Column(Text, nullable=True)
    
    # Metadata
    metadata = Column(Text, nullable=True)  # JSON stored as text
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship('User', back_populates='invoices')
    payment_method = relationship('PaymentMethod')
    line_items = relationship('InvoiceLineItem', back_populates='invoice', lazy='dynamic')
    
    def __init__(self, user_id: int, **kwargs):
        """Initialize invoice with user"""
        self.user_id = user_id
        self.invoice_number = self._generate_invoice_number()
        
        # Apply any additional kwargs
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
    
    def __repr__(self):
        return f'<Invoice {self.invoice_number} user_id={self.user_id} status={self.status.value}>'
    
    def _generate_invoice_number(self) -> str:
        """Generate a unique invoice number"""
        from datetime import datetime
        now = datetime.utcnow()
        
        # Get the latest invoice ID for sequence
        latest = db.session.query(Invoice).order_by(Invoice.id.desc()).first()
        sequence = (latest.id + 1) if latest else 1
        
        return f"HMH-{now.strftime('%Y%m')}-{sequence:04d}"
    
    # Invoice status management
    
    def is_paid(self) -> bool:
        """Check if invoice is fully paid"""
        return self.status == InvoiceStatus.PAID
    
    def is_overdue(self) -> bool:
        """Check if invoice is overdue"""
        if not self.due_date or self.is_paid():
            return False
        return datetime.utcnow() > self.due_date
    
    def days_overdue(self) -> int:
        """Get number of days invoice is overdue"""
        if not self.is_overdue():
            return 0
        return (datetime.utcnow() - self.due_date).days
    
    def mark_as_paid(self, payment_date: datetime = None) -> None:
        """Mark invoice as paid"""
        self.status = InvoiceStatus.PAID
        self.paid_at = payment_date or datetime.utcnow()
        self.amount_paid = self.total_amount
        self.amount_due = Decimal('0.00')
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def void_invoice(self, reason: str = None) -> None:
        """Void the invoice"""
        self.status = InvoiceStatus.VOID
        self.voided_at = datetime.utcnow()
        self.amount_due = Decimal('0.00')
        
        if reason:
            metadata = self.get_metadata()
            metadata['void_reason'] = reason
            self.set_metadata(metadata)
        
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    # Line item management
    
    def add_line_item(self, description: str, amount: Decimal, quantity: int = 1, 
                     unit_price: Decimal = None) -> 'InvoiceLineItem':
        """Add a line item to the invoice"""
        if unit_price is None:
            unit_price = amount / quantity if quantity > 0 else amount
        
        line_item = InvoiceLineItem(
            invoice_id=self.id,
            description=description,
            quantity=quantity,
            unit_price=unit_price,
            total_amount=amount
        )
        
        db.session.add(line_item)
        self._recalculate_totals()
        db.session.commit()
        
        return line_item
    
    def remove_line_item(self, line_item_id: int) -> bool:
        """Remove a line item from the invoice"""
        line_item = self.line_items.filter_by(id=line_item_id).first()
        if line_item:
            db.session.delete(line_item)
            self._recalculate_totals()
            db.session.commit()
            return True
        return False
    
    def _recalculate_totals(self) -> None:
        """Recalculate invoice totals based on line items"""
        self.subtotal = sum(item.total_amount for item in self.line_items)
        self.total_amount = self.subtotal + self.tax_amount - self.discount_amount
        self.amount_due = self.total_amount - self.amount_paid
        self.updated_at = datetime.utcnow()
    
    # Tax and discount management
    
    def apply_tax(self, tax_rate: Decimal, tax_description: str = "Tax") -> None:
        """Apply tax to the invoice"""
        self.tax_amount = self.subtotal * (tax_rate / 100)
        self._recalculate_totals()
        
        # Add tax as metadata
        metadata = self.get_metadata()
        metadata['tax'] = {
            'rate': float(tax_rate),
            'description': tax_description,
            'amount': float(self.tax_amount)
        }
        self.set_metadata(metadata)
        
        db.session.commit()
    
    def apply_discount(self, discount_amount: Decimal = None, discount_percent: Decimal = None,
                      description: str = "Discount") -> None:
        """Apply discount to the invoice"""
        if discount_amount:
            self.discount_amount = discount_amount
        elif discount_percent:
            self.discount_amount = self.subtotal * (discount_percent / 100)
        
        self._recalculate_totals()
        
        # Add discount as metadata
        metadata = self.get_metadata()
        metadata['discount'] = {
            'amount': float(self.discount_amount),
            'percent': float(discount_percent) if discount_percent else None,
            'description': description
        }
        self.set_metadata(metadata)
        
        db.session.commit()
    
    # Metadata management
    
    def get_metadata(self) -> Dict[str, Any]:
        """Get invoice metadata as dictionary"""
        if not self.metadata:
            return {}
        try:
            return json.loads(self.metadata)
        except (json.JSONDecodeError, TypeError):
            return {}
    
    def set_metadata(self, metadata: Dict[str, Any]) -> None:
        """Set invoice metadata from dictionary"""
        self.metadata = json.dumps(metadata)
        self.updated_at = datetime.utcnow()
    
    # Reporting and analytics
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert invoice to dictionary for API responses"""
        return {
            'id': self.id,
            'invoice_number': self.invoice_number,
            'user_id': self.user_id,
            'stripe_invoice_id': self.stripe_invoice_id,
            'status': self.status.value,
            'subtotal': float(self.subtotal),
            'tax_amount': float(self.tax_amount),
            'discount_amount': float(self.discount_amount),
            'total_amount': float(self.total_amount),
            'amount_paid': float(self.amount_paid),
            'amount_due': float(self.amount_due),
            'currency': self.currency,
            'period_start': self.period_start.isoformat() if self.period_start else None,
            'period_end': self.period_end.isoformat() if self.period_end else None,
            'invoice_date': self.invoice_date.isoformat(),
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'paid_at': self.paid_at.isoformat() if self.paid_at else None,
            'is_overdue': self.is_overdue(),
            'days_overdue': self.days_overdue(),
            'customer_email': self.customer_email,
            'customer_name': self.customer_name,
            'description': self.description,
            'line_items': [item.to_dict() for item in self.line_items],
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
    
    # Class methods
    
    @classmethod
    def create_invoice(cls, user_id: int, **kwargs) -> 'Invoice':
        """Create a new invoice"""
        invoice = cls(user_id=user_id, **kwargs)
        db.session.add(invoice)
        db.session.commit()
        return invoice
    
    @classmethod
    def get_by_stripe_id(cls, stripe_invoice_id: str) -> Optional['Invoice']:
        """Get invoice by Stripe invoice ID"""
        return cls.query.filter_by(stripe_invoice_id=stripe_invoice_id).first()
    
    @classmethod
    def get_overdue_invoices(cls) -> List['Invoice']:
        """Get all overdue invoices"""
        return cls.query.filter(
            cls.due_date < datetime.utcnow(),
            cls.status.in_([InvoiceStatus.OPEN])
        ).all()


class InvoiceLineItem(db.Model):
    """
    Invoice line item model for detailed billing.
    
    This model represents individual charges, services, or products
    on an invoice.
    """
    
    __tablename__ = 'invoice_line_items'
    
    # Primary key
    id = Column(Integer, primary_key=True)
    
    # Invoice relationship
    invoice_id = Column(Integer, ForeignKey('invoices.id'), nullable=False)
    
    # Line item details
    description = Column(String(500), nullable=False)
    quantity = Column(Integer, default=1, nullable=False)
    unit_price = Column(Numeric(10, 2), nullable=False)
    total_amount = Column(Numeric(10, 2), nullable=False)
    
    # Product information (optional)
    product_id = Column(String(255), nullable=True)
    price_id = Column(String(255), nullable=True)
    
    # Metadata
    metadata = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    invoice = relationship('Invoice', back_populates='line_items')
    
    def __repr__(self):
        return f'<InvoiceLineItem invoice_id={self.invoice_id} amount={self.total_amount}>'
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert line item to dictionary"""
        return {
            'id': self.id,
            'invoice_id': self.invoice_id,
            'description': self.description,
            'quantity': self.quantity,
            'unit_price': float(self.unit_price),
            'total_amount': float(self.total_amount),
            'product_id': self.product_id,
            'price_id': self.price_id,
            'created_at': self.created_at.isoformat()
        }


class PaymentMethod(db.Model):
    """
    Payment method model for managing user payment methods.
    
    This model handles credit cards, bank accounts, and other
    payment methods integrated with Stripe.
    """
    
    __tablename__ = 'payment_methods'
    
    # Primary key
    id = Column(Integer, primary_key=True)
    
    # User relationship
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    
    # Stripe integration
    stripe_payment_method_id = Column(String(255), unique=True, nullable=True, index=True)
    stripe_customer_id = Column(String(255), nullable=True)
    
    # Payment method details
    type = Column(Enum(PaymentMethodType), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_default = Column(Boolean, default=False, nullable=False)
    
    # Card details (for card payments)
    card_brand = Column(String(50), nullable=True)  # visa, mastercard, amex, etc.
    card_last4 = Column(String(4), nullable=True)
    card_exp_month = Column(Integer, nullable=True)
    card_exp_year = Column(Integer, nullable=True)
    card_country = Column(String(2), nullable=True)
    
    # Bank account details (for ACH payments)
    bank_name = Column(String(255), nullable=True)
    bank_account_type = Column(String(50), nullable=True)  # checking, savings
    bank_last4 = Column(String(4), nullable=True)
    bank_routing_number = Column(String(20), nullable=True)
    
    # Verification and status
    verification_status = Column(String(50), default='unverified', nullable=False)
    verification_date = Column(DateTime, nullable=True)
    
    # Metadata
    metadata = Column(Text, nullable=True)
    nickname = Column(String(255), nullable=True)  # User-defined nickname
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship('User', back_populates='payment_methods')
    
    def __repr__(self):
        return f'<PaymentMethod user_id={self.user_id} type={self.type.value} active={self.is_active}>'
    
    # Payment method management
    
    def set_as_default(self) -> None:
        """Set this payment method as the default for the user"""
        # Unset any existing default
        PaymentMethod.query.filter_by(user_id=self.user_id, is_default=True).update({'is_default': False})
        
        # Set this as default
        self.is_default = True
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def deactivate(self) -> None:
        """Deactivate this payment method"""
        self.is_active = False
        self.updated_at = datetime.utcnow()
        
        # If this was the default, we need to set another as default
        if self.is_default:
            self.is_default = False
            # Find another active payment method to set as default
            other_method = PaymentMethod.query.filter_by(
                user_id=self.user_id, 
                is_active=True
            ).filter(PaymentMethod.id != self.id).first()
            
            if other_method:
                other_method.is_default = True
        
        db.session.commit()
    
    def get_display_name(self) -> str:
        """Get a user-friendly display name for the payment method"""
        if self.nickname:
            return self.nickname
        
        if self.type == PaymentMethodType.CARD:
            brand = self.card_brand.title() if self.card_brand else "Card"
            return f"{brand} ending in {self.card_last4}"
        elif self.type == PaymentMethodType.BANK_ACCOUNT:
            return f"Bank account ending in {self.bank_last4}"
        else:
            return self.type.value.replace('_', ' ').title()
    
    def is_expired(self) -> bool:
        """Check if payment method is expired (for cards)"""
        if self.type != PaymentMethodType.CARD or not self.card_exp_month or not self.card_exp_year:
            return False
        
        now = datetime.utcnow()
        return (self.card_exp_year < now.year) or (
            self.card_exp_year == now.year and self.card_exp_month < now.month
        )
    
    def expires_soon(self, days: int = 30) -> bool:
        """Check if payment method expires within specified days"""
        if self.type != PaymentMethodType.CARD or not self.card_exp_month or not self.card_exp_year:
            return False
        
        exp_date = datetime(self.card_exp_year, self.card_exp_month, 1)
        days_until_expiry = (exp_date - datetime.utcnow()).days
        return 0 <= days_until_expiry <= days
    
    # Metadata management
    
    def get_metadata(self) -> Dict[str, Any]:
        """Get payment method metadata as dictionary"""
        if not self.metadata:
            return {}
        try:
            return json.loads(self.metadata)
        except (json.JSONDecodeError, TypeError):
            return {}
    
    def set_metadata(self, metadata: Dict[str, Any]) -> None:
        """Set payment method metadata from dictionary"""
        self.metadata = json.dumps(metadata)
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    # Reporting and analytics
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert payment method to dictionary for API responses"""
        data = {
            'id': self.id,
            'user_id': self.user_id,
            'stripe_payment_method_id': self.stripe_payment_method_id,
            'type': self.type.value,
            'is_active': self.is_active,
            'is_default': self.is_default,
            'display_name': self.get_display_name(),
            'verification_status': self.verification_status,
            'is_expired': self.is_expired(),
            'expires_soon': self.expires_soon(),
            'nickname': self.nickname,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
        
        # Add type-specific details
        if self.type == PaymentMethodType.CARD:
            data.update({
                'card_brand': self.card_brand,
                'card_last4': self.card_last4,
                'card_exp_month': self.card_exp_month,
                'card_exp_year': self.card_exp_year,
                'card_country': self.card_country
            })
        elif self.type == PaymentMethodType.BANK_ACCOUNT:
            data.update({
                'bank_name': self.bank_name,
                'bank_account_type': self.bank_account_type,
                'bank_last4': self.bank_last4
            })
        
        return data
    
    # Class methods
    
    @classmethod
    def create_payment_method(cls, user_id: int, payment_method_type: PaymentMethodType,
                            stripe_payment_method_id: str = None, **kwargs) -> 'PaymentMethod':
        """Create a new payment method"""
        payment_method = cls(
            user_id=user_id,
            type=payment_method_type,
            stripe_payment_method_id=stripe_payment_method_id,
            **kwargs
        )
        
        db.session.add(payment_method)
        db.session.commit()
        
        return payment_method
    
    @classmethod
    def get_user_default(cls, user_id: int) -> Optional['PaymentMethod']:
        """Get the user's default payment method"""
        return cls.query.filter_by(user_id=user_id, is_default=True, is_active=True).first()
    
    @classmethod
    def get_by_stripe_id(cls, stripe_payment_method_id: str) -> Optional['PaymentMethod']:
        """Get payment method by Stripe payment method ID"""
        return cls.query.filter_by(stripe_payment_method_id=stripe_payment_method_id).first()


class BillingAddress(db.Model):
    """
    Billing address model for managing user billing addresses.
    
    This model stores complete billing address information
    for invoice generation and tax calculations.
    """
    
    __tablename__ = 'billing_addresses'
    
    # Primary key
    id = Column(Integer, primary_key=True)
    
    # User relationship
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    
    # Address information
    line1 = Column(String(255), nullable=False)
    line2 = Column(String(255), nullable=True)
    city = Column(String(100), nullable=False)
    state = Column(String(100), nullable=True)
    postal_code = Column(String(20), nullable=False)
    country = Column(String(2), nullable=False, default='US')  # ISO country code
    
    # Contact information
    name = Column(String(255), nullable=True)
    company = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    email = Column(String(255), nullable=True)
    
    # Address metadata
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    verification_date = Column(DateTime, nullable=True)
    
    # Tax information
    tax_id = Column(String(100), nullable=True)  # VAT, GST, etc.
    tax_exempt = Column(Boolean, default=False, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship('User')
    
    def __repr__(self):
        return f'<BillingAddress user_id={self.user_id} {self.city}, {self.state}>'
    
    def get_formatted_address(self) -> str:
        """Get formatted address string"""
        lines = [self.line1]
        if self.line2:
            lines.append(self.line2)
        lines.append(f"{self.city}, {self.state} {self.postal_code}")
        if self.country != 'US':
            lines.append(self.country)
        return '\n'.join(lines)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert billing address to dictionary"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'line1': self.line1,
            'line2': self.line2,
            'city': self.city,
            'state': self.state,
            'postal_code': self.postal_code,
            'country': self.country,
            'name': self.name,
            'company': self.company,
            'phone': self.phone,
            'email': self.email,
            'is_active': self.is_active,
            'is_verified': self.is_verified,
            'tax_id': self.tax_id,
            'tax_exempt': self.tax_exempt,
            'formatted_address': self.get_formatted_address(),
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
    
    @classmethod
    def create_address(cls, user_id: int, **kwargs) -> 'BillingAddress':
        """Create a new billing address"""
        address = cls(user_id=user_id, **kwargs)
        db.session.add(address)
        db.session.commit()
        return address
    
    @classmethod
    def get_user_address(cls, user_id: int) -> Optional['BillingAddress']:
        """Get the user's active billing address"""
        return cls.query.filter_by(user_id=user_id, is_active=True).first()
