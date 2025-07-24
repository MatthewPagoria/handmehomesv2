"""
Support and Company Routes
HandMeHomes Professional Support and Company Information
"""

from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for, send_file
from flask_login import login_required, current_user
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from models.career_models import CareerApplication, FAQ, SuccessStory, PressRelease, HelpArticle
import os
import json
from datetime import datetime
from werkzeug.utils import secure_filename
import io

support_company = Blueprint('support_company', __name__)

# Database connection
RAILWAY_POSTGRES_URL = "postgresql://postgres:mYmhZjJDpPDoWNMERabvZCPLnMsTSXgN@turntable.proxy.rlwy.net:12920/railway"
engine = create_engine(RAILWAY_POSTGRES_URL)
Session = sessionmaker(bind=engine)

# Support Routes
@support_company.route('/support/help-center')
def help_center():
    """Help Center Page"""
    try:
        session = Session()
        articles = session.query(HelpArticle).filter_by(is_active=True).order_by(HelpArticle.order).all()
        
        # Group by category
        categories = {}
        for article in articles:
            if article.category not in categories:
                categories[article.category] = []
            categories[article.category].append(article)
        
        session.close()
        return render_template('support/help_center.html', categories=categories)
    except Exception as e:
        return render_template('support/help_center.html', categories={}, error=str(e))

@support_company.route('/support/investment-guide')
def investment_guide():
    """Investment Guide Page"""
    return render_template('support/investment_guide.html')

@support_company.route('/support/market-research')
def market_research():
    """Market Research Page"""
    return render_template('support/market_research.html')

@support_company.route('/support/faq')
def faq():
    """FAQ Page"""
    try:
        session = Session()
        faqs = session.query(FAQ).filter_by(is_active=True).order_by(FAQ.order).all()
        
        # Group by category
        categories = {}
        for faq in faqs:
            if faq.category not in categories:
                categories[faq.category] = []
            categories[faq.category].append(faq)
        
        session.close()
        return render_template('support/faq.html', categories=categories)
    except Exception as e:
        return render_template('support/faq.html', categories={}, error=str(e))

@support_company.route('/api/faq/search')
def search_faq():
    """Search FAQ entries"""
    try:
        query = request.args.get('q', '').lower()
        session = Session()
        
        if query:
            faqs = session.query(FAQ).filter(
                FAQ.is_active == True,
                (FAQ.question.ilike(f'%{query}%')) | 
                (FAQ.answer.ilike(f'%{query}%')) |
                (FAQ.tags.ilike(f'%{query}%'))
            ).order_by(FAQ.order).all()
        else:
            faqs = session.query(FAQ).filter_by(is_active=True).order_by(FAQ.order).all()
        
        results = []
        for faq in faqs:
            results.append({
                'id': faq.id,
                'question': faq.question,
                'answer': faq.answer,
                'category': faq.category,
                'tags': faq.tags
            })
        
        session.close()
        return jsonify({'success': True, 'results': results})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

# Company Routes
@support_company.route('/company/about')
def about():
    """About HandMeHomes Page"""
    return render_template('company/about.html')

@support_company.route('/company/mission')
def mission():
    """Our Mission Page"""
    return render_template('company/mission.html')

@support_company.route('/company/success-stories')
def success_stories():
    """Success Stories Page"""
    try:
        session = Session()
        featured_stories = session.query(SuccessStory).filter_by(is_featured=True, is_active=True).order_by(SuccessStory.created_at.desc()).all()
        all_stories = session.query(SuccessStory).filter_by(is_active=True).order_by(SuccessStory.created_at.desc()).all()
        
        session.close()
        return render_template('company/success_stories.html', 
                             featured_stories=featured_stories, 
                             all_stories=all_stories)
    except Exception as e:
        return render_template('company/success_stories.html', 
                             featured_stories=[], 
                             all_stories=[], 
                             error=str(e))

@support_company.route('/company/press-media')
def press_media():
    """Press & Media Page"""
    try:
        session = Session()
        press_releases = session.query(PressRelease).filter_by(media_type='press_release', is_active=True).order_by(PressRelease.created_at.desc()).all()
        media_coverage = session.query(PressRelease).filter_by(media_type='media_coverage', is_active=True).order_by(PressRelease.created_at.desc()).all()
        news = session.query(PressRelease).filter_by(media_type='news', is_active=True).order_by(PressRelease.created_at.desc()).all()
        
        session.close()
        return render_template('company/press_media.html', 
                             press_releases=press_releases,
                             media_coverage=media_coverage,
                             news=news)
    except Exception as e:
        return render_template('company/press_media.html', 
                             press_releases=[],
                             media_coverage=[],
                             news=[],
                             error=str(e))

@support_company.route('/company/careers')
def careers():
    """Careers Page"""
    return render_template('company/careers.html')

@support_company.route('/company/careers/apply', methods=['POST'])
def submit_career_application():
    """Submit career application"""
    try:
        # Get form data
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        location = request.form.get('location', '').strip()
        
        profession = request.form.get('profession', '').strip()
        years_experience = request.form.get('years_experience', '').strip()
        current_company = request.form.get('current_company', '').strip()
        current_position = request.form.get('current_position', '').strip()
        
        primary_skills = request.form.get('primary_skills', '').strip()
        secondary_skills = request.form.get('secondary_skills', '').strip()
        certifications = request.form.get('certifications', '').strip()
        
        relevant_experience = request.form.get('relevant_experience', '').strip()
        notable_achievements = request.form.get('notable_achievements', '').strip()
        real_estate_experience = request.form.get('real_estate_experience', '').strip()
        
        career_goals = request.form.get('career_goals', '').strip()
        why_handmehomes = request.form.get('why_handmehomes', '').strip()
        salary_expectations = request.form.get('salary_expectations', '').strip()
        
        availability = request.form.get('availability', '').strip()
        start_date = request.form.get('start_date', '').strip()
        remote_preference = request.form.get('remote_preference', '').strip()
        
        # Validate required fields
        required_fields = [
            first_name, last_name, email, profession, years_experience,
            primary_skills, relevant_experience, career_goals, why_handmehomes, availability
        ]
        
        if not all(required_fields):
            flash('Please fill in all required fields.', 'error')
            return redirect(url_for('support_company.careers'))
        
        # Handle file upload
        resume_filename = None
        resume_data = None
        resume_content_type = None
        
        if 'resume' in request.files:
            file = request.files['resume']
            if file and file.filename:
                filename = secure_filename(file.filename)
                if filename:
                    resume_filename = filename
                    resume_data = file.read()
                    resume_content_type = file.content_type
        
        # Create application
        session = Session()
        application = CareerApplication(
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            location=location,
            profession=profession,
            years_experience=years_experience,
            current_company=current_company,
            current_position=current_position,
            primary_skills=primary_skills,
            secondary_skills=secondary_skills,
            certifications=certifications,
            relevant_experience=relevant_experience,
            notable_achievements=notable_achievements,
            real_estate_experience=real_estate_experience,
            career_goals=career_goals,
            why_handmehomes=why_handmehomes,
            salary_expectations=salary_expectations,
            availability=availability,
            start_date=start_date,
            remote_preference=remote_preference,
            resume_filename=resume_filename,
            resume_data=resume_data,
            resume_content_type=resume_content_type
        )
        
        session.add(application)
        session.commit()
        session.close()
        
        flash('Your application has been submitted successfully! We will contact you if a position matching your skills becomes available.', 'success')
        return redirect(url_for('support_company.careers'))
        
    except Exception as e:
        flash(f'An error occurred while submitting your application: {str(e)}', 'error')
        return redirect(url_for('support_company.careers'))

# Admin Routes for Content Management
@support_company.route('/admin/career-applications')
@login_required
def admin_career_applications():
    """Admin view of career applications"""
    if not current_user.is_specific_admin():
        flash('Access denied.', 'error')
        return redirect(url_for('index'))
    
    try:
        session = Session()
        applications = session.query(CareerApplication).order_by(CareerApplication.created_at.desc()).all()
        session.close()
        
        return render_template('admin/career_applications.html', applications=applications)
    except Exception as e:
        return render_template('admin/career_applications.html', applications=[], error=str(e))

@support_company.route('/admin/career-applications/<int:app_id>/status', methods=['POST'])
@login_required
def update_application_status(app_id):
    """Update application status"""
    if not current_user.is_specific_admin():
        return jsonify({'success': False, 'error': 'Access denied'})
    
    try:
        data = request.get_json()
        new_status = data.get('status')
        notes = data.get('notes', '')
        
        session = Session()
        application = session.query(CareerApplication).filter_by(id=app_id).first()
        
        if application:
            application.status = new_status
            application.notes = notes
            application.updated_at = datetime.utcnow()
            
            if new_status == 'contacted':
                application.contacted = True
                application.contacted_at = datetime.utcnow()
                application.contacted_by = current_user.email
            
            session.commit()
            session.close()
            
            return jsonify({'success': True})
        else:
            session.close()
            return jsonify({'success': False, 'error': 'Application not found'})
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@support_company.route('/admin/career-applications/<int:app_id>/resume')
@login_required
def download_resume(app_id):
    """Download resume file"""
    if not current_user.is_specific_admin():
        flash('Access denied.', 'error')
        return redirect(url_for('support_company.admin_career_applications'))
    
    try:
        session = Session()
        application = session.query(CareerApplication).filter_by(id=app_id).first()
        
        if application and application.resume_data:
            session.close()
            return send_file(
                io.BytesIO(application.resume_data),
                mimetype=application.resume_content_type or 'application/octet-stream',
                as_attachment=True,
                download_name=application.resume_filename or 'resume.pdf'
            )
        else:
            session.close()
            flash('Resume not found.', 'error')
            return redirect(url_for('support_company.admin_career_applications'))
            
    except Exception as e:
        flash(f'Error downloading resume: {str(e)}', 'error')
        return redirect(url_for('support_company.admin_career_applications'))

# Content Management Routes
@support_company.route('/admin/faqs')
@login_required
def admin_faqs():
    """Admin FAQ management"""
    if not current_user.is_specific_admin():
        flash('Access denied.', 'error')
        return redirect(url_for('index'))
    
    try:
        session = Session()
        faqs = session.query(FAQ).order_by(FAQ.category, FAQ.order).all()
        session.close()
        
        return render_template('admin/faqs.html', faqs=faqs)
    except Exception as e:
        return render_template('admin/faqs.html', faqs=[], error=str(e))

@support_company.route('/admin/success-stories')
@login_required
def admin_success_stories():
    """Admin success stories management"""
    if not current_user.is_specific_admin():
        flash('Access denied.', 'error')
        return redirect(url_for('index'))
    
    try:
        session = Session()
        stories = session.query(SuccessStory).order_by(SuccessStory.created_at.desc()).all()
        session.close()
        
        return render_template('admin/success_stories.html', stories=stories)
    except Exception as e:
        return render_template('admin/success_stories.html', stories=[], error=str(e))

@support_company.route('/admin/press-releases')
@login_required
def admin_press_releases():
    """Admin press releases management"""
    if not current_user.is_specific_admin():
        flash('Access denied.', 'error')
        return redirect(url_for('index'))
    
    try:
        session = Session()
        releases = session.query(PressRelease).order_by(PressRelease.created_at.desc()).all()
        session.close()
        
        return render_template('admin/press_releases.html', releases=releases)
    except Exception as e:
        return render_template('admin/press_releases.html', releases=[], error=str(e)) 