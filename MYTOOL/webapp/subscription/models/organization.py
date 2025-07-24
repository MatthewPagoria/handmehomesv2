"""
Organization Models
==================

Models for managing enterprise organizations and team functionality.
"""

from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, Decimal as SQLDecimal, ForeignKey, Enum
from sqlalchemy.orm import relationship
from . import db
import json
from typing import Dict, List, Optional, Any
import enum
import secrets


class OrganizationStatus(enum.Enum):
    """Organization status enumeration"""
    ACTIVE = "active"
    SUSPENDED = "suspended"
    PENDING = "pending"
    CANCELED = "canceled"


class MemberRole(enum.Enum):
    """Organization member role enumeration"""
    OWNER = "owner"           # Full control, billing
    ADMIN = "admin"           # User management, settings
    MEMBER = "member"         # Basic access
    READONLY = "readonly"     # View-only access
    BILLING = "billing"       # Billing management only


class InvitationStatus(enum.Enum):
    """Invitation status enumeration"""
    PENDING = "pending"
    ACCEPTED = "accepted"
    EXPIRED = "expired"
    REVOKED = "revoked"


class Organization(db.Model):
    """
    Organization model for enterprise team management.
    
    This model provides multi-user functionality for Enterprise
    tier subscriptions, including team management, billing
    consolidation, and access control.
    """
    
    __tablename__ = 'organizations'
    
    # Primary key
    id = Column(Integer, primary_key=True)
    
    # Organization details
    name = Column(String(255), nullable=False)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    website = Column(String(255), nullable=True)
    
    # Contact information
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    
    # Address information
    address_line1 = Column(String(255), nullable=True)
    address_line2 = Column(String(255), nullable=True)
    city = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    postal_code = Column(String(20), nullable=True)
    country = Column(String(2), nullable=True, default='US')
    
    # Organization status
    status = Column(Enum(OrganizationStatus), default=OrganizationStatus.ACTIVE, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    verification_date = Column(DateTime, nullable=True)
    
    # Subscription and billing
    subscription_id = Column(Integer, ForeignKey('subscriptions.id'), nullable=True)
    billing_email = Column(String(255), nullable=True)
    tax_id = Column(String(100), nullable=True)  # EIN, VAT, etc.
    
    # Limits and quotas
    max_members = Column(Integer, default=10, nullable=False)
    max_projects = Column(Integer, default=5, nullable=False)
    max_searches_per_month = Column(Integer, default=1000, nullable=False)
    
    # Usage tracking
    current_members = Column(Integer, default=0, nullable=False)
    current_projects = Column(Integer, default=0, nullable=False)
    searches_used_this_month = Column(Integer, default=0, nullable=False)
    
    # Settings and preferences
    settings = Column(Text, nullable=True)  # JSON stored as text
    features = Column(Text, nullable=True)  # JSON list of enabled features
    
    # Security settings
    require_2fa = Column(Boolean, default=False, nullable=False)
    sso_enabled = Column(Boolean, default=False, nullable=False)
    sso_domain = Column(String(255), nullable=True)
    allowed_domains = Column(Text, nullable=True)  # Comma-separated list
    
    # API and integration
    api_key = Column(String(255), nullable=True, unique=True)
    webhook_url = Column(String(500), nullable=True)
    webhook_secret = Column(String(255), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    subscription = relationship('Subscription')
    members = relationship('OrganizationMember', back_populates='organization', lazy='dynamic')
    invitations = relationship('OrganizationInvitation', back_populates='organization', lazy='dynamic')
    
    def __init__(self, name: str, slug: str = None, **kwargs):
        """Initialize organization"""
        self.name = name
        self.slug = slug or self._generate_slug(name)
        
        # Generate API key
        self.api_key = self._generate_api_key()
        
        # Apply any additional kwargs
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
    
    def __repr__(self):
        return f'<Organization {self.name} ({self.slug})>'
    
    def _generate_slug(self, name: str) -> str:
        """Generate a unique slug from organization name"""
        import re
        
        # Convert to lowercase and replace spaces/special chars with hyphens
        slug = re.sub(r'[^\w\s-]', '', name.lower())
        slug = re.sub(r'[\s_-]+', '-', slug)
        slug = slug.strip('-')
        
        # Ensure uniqueness
        base_slug = slug
        counter = 1
        while Organization.query.filter_by(slug=slug).first():
            slug = f"{base_slug}-{counter}"
            counter += 1
        
        return slug
    
    def _generate_api_key(self) -> str:
        """Generate a unique API key"""
        prefix = "hmh_org"
        key = f"{prefix}_{secrets.token_urlsafe(32)}"
        
        # Ensure uniqueness
        while Organization.query.filter_by(api_key=key).first():
            key = f"{prefix}_{secrets.token_urlsafe(32)}"
        
        return key
    
    # Organization management
    
    def is_active(self) -> bool:
        """Check if organization is active"""
        return self.status == OrganizationStatus.ACTIVE
    
    def can_add_members(self) -> bool:
        """Check if organization can add more members"""
        return self.current_members < self.max_members
    
    def can_add_projects(self) -> bool:
        """Check if organization can add more projects"""
        return self.current_projects < self.max_projects
    
    def can_search(self) -> bool:
        """Check if organization has remaining search quota"""
        return self.searches_used_this_month < self.max_searches_per_month
    
    def get_remaining_searches(self) -> int:
        """Get remaining search quota"""
        return max(0, self.max_searches_per_month - self.searches_used_this_month)
    
    def increment_search_count(self) -> bool:
        """Increment organization search count"""
        if not self.can_search():
            return False
        
        self.searches_used_this_month += 1
        self.updated_at = datetime.utcnow()
        db.session.commit()
        return True
    
    def reset_monthly_usage(self) -> None:
        """Reset monthly usage counters"""
        self.searches_used_this_month = 0
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    # Member management
    
    def add_member(self, user_id: int, role: MemberRole = MemberRole.MEMBER,
                  invited_by: int = None) -> 'OrganizationMember':
        """Add a member to the organization"""
        if not self.can_add_members():
            raise ValueError("Organization has reached maximum member limit")
        
        # Check if user is already a member
        existing = self.members.filter_by(user_id=user_id).first()
        if existing:
            raise ValueError("User is already a member of this organization")
        
        member = OrganizationMember(
            organization_id=self.id,
            user_id=user_id,
            role=role,
            invited_by=invited_by,
            joined_at=datetime.utcnow()
        )
        
        db.session.add(member)
        
        # Update member count
        self.current_members += 1
        self.updated_at = datetime.utcnow()
        
        db.session.commit()
        return member
    
    def remove_member(self, user_id: int) -> bool:
        """Remove a member from the organization"""
        member = self.members.filter_by(user_id=user_id).first()
        if not member:
            return False
        
        # Can't remove the last owner
        if member.role == MemberRole.OWNER and self.get_owners_count() <= 1:
            raise ValueError("Cannot remove the last owner")
        
        db.session.delete(member)
        
        # Update member count
        self.current_members = max(0, self.current_members - 1)
        self.updated_at = datetime.utcnow()
        
        db.session.commit()
        return True
    
    def update_member_role(self, user_id: int, new_role: MemberRole) -> bool:
        """Update a member's role"""
        member = self.members.filter_by(user_id=user_id).first()
        if not member:
            return False
        
        # Can't demote the last owner
        if (member.role == MemberRole.OWNER and new_role != MemberRole.OWNER and 
            self.get_owners_count() <= 1):
            raise ValueError("Cannot demote the last owner")
        
        member.role = new_role
        member.updated_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
        
        db.session.commit()
        return True
    
    def get_owners_count(self) -> int:
        """Get number of owners in the organization"""
        return self.members.filter_by(role=MemberRole.OWNER).count()
    
    def get_member(self, user_id: int) -> Optional['OrganizationMember']:
        """Get organization member by user ID"""
        return self.members.filter_by(user_id=user_id).first()
    
    def is_member(self, user_id: int) -> bool:
        """Check if user is a member of the organization"""
        return self.members.filter_by(user_id=user_id).first() is not None
    
    def user_has_permission(self, user_id: int, permission: str) -> bool:
        """Check if user has a specific permission"""
        member = self.get_member(user_id)
        if not member:
            return False
        
        return member.has_permission(permission)
    
    # Invitation management
    
    def invite_member(self, email: str, role: MemberRole, invited_by: int) -> 'OrganizationInvitation':
        """Invite a new member to the organization"""
        if not self.can_add_members():
            raise ValueError("Organization has reached maximum member limit")
        
        # Check if already invited
        existing = self.invitations.filter_by(
            email=email,
            status=InvitationStatus.PENDING
        ).first()
        if existing:
            raise ValueError("User already has a pending invitation")
        
        invitation = OrganizationInvitation(
            organization_id=self.id,
            email=email,
            role=role,
            invited_by=invited_by,
            expires_at=datetime.utcnow() + timedelta(days=7)  # 7-day expiry
        )
        
        db.session.add(invitation)
        db.session.commit()
        
        return invitation
    
    def get_pending_invitations(self) -> List['OrganizationInvitation']:
        """Get all pending invitations"""
        return self.invitations.filter_by(status=InvitationStatus.PENDING).all()
    
    # Settings and preferences
    
    def get_settings(self) -> Dict[str, Any]:
        """Get organization settings as dictionary"""
        if not self.settings:
            return {}
        try:
            return json.loads(self.settings)
        except (json.JSONDecodeError, TypeError):
            return {}
    
    def set_settings(self, settings: Dict[str, Any]) -> None:
        """Set organization settings from dictionary"""
        self.settings = json.dumps(settings)
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def update_setting(self, key: str, value: Any) -> None:
        """Update a single setting"""
        settings = self.get_settings()
        settings[key] = value
        self.set_settings(settings)
    
    def get_features_list(self) -> List[str]:
        """Get list of enabled features"""
        if not self.features:
            return []
        try:
            return json.loads(self.features)
        except (json.JSONDecodeError, TypeError):
            return []
    
    def set_features_list(self, features: List[str]) -> None:
        """Set list of enabled features"""
        self.features = json.dumps(features)
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def has_feature(self, feature: str) -> bool:
        """Check if organization has a specific feature enabled"""
        return feature in self.get_features_list()
    
    # Security methods
    
    def regenerate_api_key(self) -> str:
        """Regenerate the organization's API key"""
        self.api_key = self._generate_api_key()
        self.updated_at = datetime.utcnow()
        db.session.commit()
        return self.api_key
    
    def is_domain_allowed(self, email: str) -> bool:
        """Check if email domain is allowed for this organization"""
        if not self.allowed_domains:
            return True
        
        domain = email.split('@')[-1].lower()
        allowed = [d.strip().lower() for d in self.allowed_domains.split(',')]
        return domain in allowed
    
    # Analytics and reporting
    
    def get_usage_summary(self) -> Dict[str, Any]:
        """Get organization usage summary"""
        return {
            'members': {
                'current': self.current_members,
                'max': self.max_members,
                'utilization': (self.current_members / self.max_members) * 100 if self.max_members > 0 else 0
            },
            'projects': {
                'current': self.current_projects,
                'max': self.max_projects,
                'utilization': (self.current_projects / self.max_projects) * 100 if self.max_projects > 0 else 0
            },
            'searches': {
                'used': self.searches_used_this_month,
                'quota': self.max_searches_per_month,
                'remaining': self.get_remaining_searches(),
                'utilization': (self.searches_used_this_month / self.max_searches_per_month) * 100 if self.max_searches_per_month > 0 else 0
            }
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert organization to dictionary for API responses"""
        return {
            'id': self.id,
            'name': self.name,
            'slug': self.slug,
            'description': self.description,
            'website': self.website,
            'email': self.email,
            'phone': self.phone,
            'address': {
                'line1': self.address_line1,
                'line2': self.address_line2,
                'city': self.city,
                'state': self.state,
                'postal_code': self.postal_code,
                'country': self.country
            },
            'status': self.status.value,
            'is_verified': self.is_verified,
            'verification_date': self.verification_date.isoformat() if self.verification_date else None,
            'subscription_id': self.subscription_id,
            'billing_email': self.billing_email,
            'tax_id': self.tax_id,
            'limits': {
                'max_members': self.max_members,
                'max_projects': self.max_projects,
                'max_searches_per_month': self.max_searches_per_month
            },
            'usage': self.get_usage_summary(),
            'settings': self.get_settings(),
            'features': self.get_features_list(),
            'security': {
                'require_2fa': self.require_2fa,
                'sso_enabled': self.sso_enabled,
                'sso_domain': self.sso_domain,
                'allowed_domains': self.allowed_domains.split(',') if self.allowed_domains else []
            },
            'api_key': self.api_key,
            'webhook_url': self.webhook_url,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
    
    # Class methods
    
    @classmethod
    def create_organization(cls, name: str, owner_user_id: int, **kwargs) -> 'Organization':
        """Create a new organization with an owner"""
        org = cls(name=name, **kwargs)
        db.session.add(org)
        db.session.flush()  # Get the ID
        
        # Add the owner as the first member
        owner = OrganizationMember(
            organization_id=org.id,
            user_id=owner_user_id,
            role=MemberRole.OWNER,
            joined_at=datetime.utcnow()
        )
        db.session.add(owner)
        
        # Update member count
        org.current_members = 1
        
        db.session.commit()
        return org
    
    @classmethod
    def get_by_slug(cls, slug: str) -> Optional['Organization']:
        """Get organization by slug"""
        return cls.query.filter_by(slug=slug).first()
    
    @classmethod
    def get_by_api_key(cls, api_key: str) -> Optional['Organization']:
        """Get organization by API key"""
        return cls.query.filter_by(api_key=api_key).first()


class OrganizationMember(db.Model):
    """
    Organization member model for tracking team members.
    
    This model manages organization membership, roles,
    and permissions for team collaboration.
    """
    
    __tablename__ = 'organization_members'
    
    # Primary key
    id = Column(Integer, primary_key=True)
    
    # References
    organization_id = Column(Integer, ForeignKey('organizations.id'), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    
    # Member details
    role = Column(Enum(MemberRole), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Invitation tracking
    invited_by = Column(Integer, ForeignKey('users.id'), nullable=True)
    joined_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Access control
    permissions = Column(Text, nullable=True)  # JSON list of custom permissions
    last_access = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    organization = relationship('Organization', back_populates='members')
    user = relationship('User', foreign_keys=[user_id])
    inviter = relationship('User', foreign_keys=[invited_by])
    
    def __repr__(self):
        return f'<OrganizationMember org_id={self.organization_id} user_id={self.user_id} role={self.role.value}>'
    
    # Permission management
    
    def get_permissions(self) -> List[str]:
        """Get list of custom permissions"""
        if not self.permissions:
            return []
        try:
            return json.loads(self.permissions)
        except (json.JSONDecodeError, TypeError):
            return []
    
    def set_permissions(self, permissions: List[str]) -> None:
        """Set list of custom permissions"""
        self.permissions = json.dumps(permissions)
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def has_permission(self, permission: str) -> bool:
        """Check if member has a specific permission"""
        # Role-based permissions
        if self.role == MemberRole.OWNER:
            return True  # Owners have all permissions
        elif self.role == MemberRole.ADMIN:
            admin_permissions = [
                'manage_members', 'view_billing', 'manage_settings',
                'view_analytics', 'manage_projects', 'view_usage'
            ]
            if permission in admin_permissions:
                return True
        elif self.role == MemberRole.BILLING:
            billing_permissions = ['view_billing', 'manage_billing', 'view_usage']
            if permission in billing_permissions:
                return True
        elif self.role == MemberRole.READONLY:
            readonly_permissions = ['view_properties', 'view_analytics']
            if permission in readonly_permissions:
                return True
        
        # Check custom permissions
        return permission in self.get_permissions()
    
    def add_permission(self, permission: str) -> None:
        """Add a custom permission"""
        permissions = self.get_permissions()
        if permission not in permissions:
            permissions.append(permission)
            self.set_permissions(permissions)
    
    def remove_permission(self, permission: str) -> None:
        """Remove a custom permission"""
        permissions = self.get_permissions()
        if permission in permissions:
            permissions.remove(permission)
            self.set_permissions(permissions)
    
    def update_last_access(self) -> None:
        """Update last access timestamp"""
        self.last_access = datetime.utcnow()
        db.session.commit()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert member to dictionary for API responses"""
        return {
            'id': self.id,
            'organization_id': self.organization_id,
            'user_id': self.user_id,
            'role': self.role.value,
            'is_active': self.is_active,
            'invited_by': self.invited_by,
            'joined_at': self.joined_at.isoformat(),
            'permissions': self.get_permissions(),
            'last_access': self.last_access.isoformat() if self.last_access else None,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }


class OrganizationInvitation(db.Model):
    """
    Organization invitation model for managing team invitations.
    
    This model handles the invitation workflow for adding
    new members to organizations.
    """
    
    __tablename__ = 'organization_invitations'
    
    # Primary key
    id = Column(Integer, primary_key=True)
    
    # References
    organization_id = Column(Integer, ForeignKey('organizations.id'), nullable=False, index=True)
    invited_by = Column(Integer, ForeignKey('users.id'), nullable=False)
    
    # Invitation details
    email = Column(String(255), nullable=False, index=True)
    role = Column(Enum(MemberRole), nullable=False)
    status = Column(Enum(InvitationStatus), default=InvitationStatus.PENDING, nullable=False)
    
    # Invitation token
    token = Column(String(255), unique=True, nullable=False)
    
    # Timing
    expires_at = Column(DateTime, nullable=False)
    accepted_at = Column(DateTime, nullable=True)
    revoked_at = Column(DateTime, nullable=True)
    
    # Optional message
    message = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    organization = relationship('Organization', back_populates='invitations')
    inviter = relationship('User')
    
    def __init__(self, organization_id: int, email: str, role: MemberRole, invited_by: int, **kwargs):
        """Initialize invitation with token"""
        self.organization_id = organization_id
        self.email = email
        self.role = role
        self.invited_by = invited_by
        self.token = self._generate_token()
        
        # Apply any additional kwargs
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
    
    def __repr__(self):
        return f'<OrganizationInvitation {self.email} to org_id={self.organization_id} status={self.status.value}>'
    
    def _generate_token(self) -> str:
        """Generate a unique invitation token"""
        token = secrets.token_urlsafe(32)
        
        # Ensure uniqueness
        while OrganizationInvitation.query.filter_by(token=token).first():
            token = secrets.token_urlsafe(32)
        
        return token
    
    # Invitation management
    
    def is_valid(self) -> bool:
        """Check if invitation is valid and can be accepted"""
        return (
            self.status == InvitationStatus.PENDING and
            datetime.utcnow() < self.expires_at
        )
    
    def is_expired(self) -> bool:
        """Check if invitation has expired"""
        return datetime.utcnow() >= self.expires_at
    
    def accept(self, user_id: int) -> 'OrganizationMember':
        """Accept the invitation and create organization membership"""
        if not self.is_valid():
            raise ValueError("Invitation is not valid or has expired")
        
        # Create organization membership
        member = self.organization.add_member(
            user_id=user_id,
            role=self.role,
            invited_by=self.invited_by
        )
        
        # Update invitation status
        self.status = InvitationStatus.ACCEPTED
        self.accepted_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
        
        db.session.commit()
        return member
    
    def revoke(self) -> None:
        """Revoke the invitation"""
        self.status = InvitationStatus.REVOKED
        self.revoked_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def extend_expiry(self, days: int = 7) -> None:
        """Extend the invitation expiry"""
        self.expires_at = datetime.utcnow() + timedelta(days=days)
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert invitation to dictionary for API responses"""
        return {
            'id': self.id,
            'organization_id': self.organization_id,
            'email': self.email,
            'role': self.role.value,
            'status': self.status.value,
            'token': self.token,
            'expires_at': self.expires_at.isoformat(),
            'accepted_at': self.accepted_at.isoformat() if self.accepted_at else None,
            'revoked_at': self.revoked_at.isoformat() if self.revoked_at else None,
            'message': self.message,
            'is_valid': self.is_valid(),
            'is_expired': self.is_expired(),
            'invited_by': self.invited_by,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
    
    # Class methods
    
    @classmethod
    def get_by_token(cls, token: str) -> Optional['OrganizationInvitation']:
        """Get invitation by token"""
        return cls.query.filter_by(token=token).first()
    
    @classmethod
    def cleanup_expired(cls) -> int:
        """Mark expired invitations as expired"""
        now = datetime.utcnow()
        expired_invitations = cls.query.filter(
            cls.status == InvitationStatus.PENDING,
            cls.expires_at < now
        ).all()
        
        count = 0
        for invitation in expired_invitations:
            invitation.status = InvitationStatus.EXPIRED
            invitation.updated_at = now
            count += 1
        
        db.session.commit()
        return count
