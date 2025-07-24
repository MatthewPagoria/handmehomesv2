"""
Career Application Database Models
HandMeHomes Professional Career Management System
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, LargeBinary
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func

Base = declarative_base()

class CareerApplication(Base):
    """Career application model for job candidates"""
    __tablename__ = 'career_applications'
    
    id = Column(Integer, primary_key=True)
    
    # Personal Information
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), nullable=False)
    phone = Column(String(20), nullable=True)
    location = Column(String(255), nullable=True)
    
    # Professional Information
    profession = Column(String(255), nullable=False)
    years_experience = Column(String(50), nullable=False)
    current_company = Column(String(255), nullable=True)
    current_position = Column(String(255), nullable=True)
    
    # Skills and Expertise
    primary_skills = Column(Text, nullable=False)
    secondary_skills = Column(Text, nullable=True)
    certifications = Column(Text, nullable=True)
    
    # Experience Details
    relevant_experience = Column(Text, nullable=False)
    notable_achievements = Column(Text, nullable=True)
    real_estate_experience = Column(Text, nullable=True)
    
    # Career Goals
    career_goals = Column(Text, nullable=False)
    why_handmehomes = Column(Text, nullable=False)
    salary_expectations = Column(String(100), nullable=True)
    
    # Availability
    availability = Column(String(100), nullable=False)
    start_date = Column(String(100), nullable=True)
    remote_preference = Column(String(50), nullable=True)
    
    # Resume/CV
    resume_filename = Column(String(255), nullable=True)
    resume_data = Column(LargeBinary, nullable=True)
    resume_content_type = Column(String(100), nullable=True)
    
    # Application Status
    status = Column(String(50), default='pending')  # pending, reviewed, contacted, hired, rejected
    notes = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Contact Tracking
    contacted = Column(Boolean, default=False)
    contacted_at = Column(DateTime, nullable=True)
    contacted_by = Column(String(255), nullable=True)
    
    def __repr__(self):
        return f"<CareerApplication(id={self.id}, name='{self.first_name} {self.last_name}', profession='{self.profession}')>"
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    @property
    def application_age_days(self):
        return (datetime.utcnow() - self.created_at).days

class FAQ(Base):
    """FAQ entries for help center"""
    __tablename__ = 'faqs'
    
    id = Column(Integer, primary_key=True)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    category = Column(String(100), nullable=False)
    tags = Column(String(255), nullable=True)
    order = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    def __repr__(self):
        return f"<FAQ(id={self.id}, question='{self.question[:50]}...')>"

class SuccessStory(Base):
    """Success stories and testimonials"""
    __tablename__ = 'success_stories'
    
    id = Column(Integer, primary_key=True)
    title = Column(String(255), nullable=False)
    subtitle = Column(String(255), nullable=True)
    content = Column(Text, nullable=False)
    author_name = Column(String(255), nullable=False)
    author_title = Column(String(255), nullable=True)
    author_location = Column(String(255), nullable=True)
    investment_amount = Column(String(100), nullable=True)
    roi_percentage = Column(String(50), nullable=True)
    property_type = Column(String(100), nullable=True)
    location = Column(String(255), nullable=True)
    featured_image = Column(String(255), nullable=True)
    is_featured = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    def __repr__(self):
        return f"<SuccessStory(id={self.id}, title='{self.title}')>"

class PressRelease(Base):
    """Press releases and media coverage"""
    __tablename__ = 'press_releases'
    
    id = Column(Integer, primary_key=True)
    title = Column(String(255), nullable=False)
    subtitle = Column(String(255), nullable=True)
    content = Column(Text, nullable=False)
    author = Column(String(255), nullable=True)
    publication_date = Column(DateTime, nullable=True)
    external_link = Column(String(500), nullable=True)
    media_type = Column(String(50), nullable=False)  # press_release, media_coverage, news
    featured_image = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    def __repr__(self):
        return f"<PressRelease(id={self.id}, title='{self.title}')>"

class HelpArticle(Base):
    """Help center articles"""
    __tablename__ = 'help_articles'
    
    id = Column(Integer, primary_key=True)
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    category = Column(String(100), nullable=False)
    subcategory = Column(String(100), nullable=True)
    tags = Column(String(255), nullable=True)
    order = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    def __repr__(self):
        return f"<HelpArticle(id={self.id}, title='{self.title}')>" 