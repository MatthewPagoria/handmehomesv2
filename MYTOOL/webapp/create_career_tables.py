#!/usr/bin/env python3
"""
Database Migration Script for Career System and Content Management
HandMeHomes Professional Platform Enhancement
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from models.career_models import Base, CareerApplication, FAQ, SuccessStory, PressRelease, HelpArticle

# Force Railway PostgreSQL connection
RAILWAY_POSTGRES_URL = "postgresql://postgres:mYmhZjJDpPDoWNMERabvZCPLnMsTSXgN@turntable.proxy.rlwy.net:12920/railway"
os.environ['DATABASE_URL'] = RAILWAY_POSTGRES_URL

def create_tables():
    """Create all new tables in the database"""
    try:
        # Create engine
        engine = create_engine(RAILWAY_POSTGRES_URL)
        
        print("🔧 Creating new database tables...")
        
        # Create all tables
        Base.metadata.create_all(engine)
        
        print("✅ All tables created successfully!")
        
        # Verify tables exist
        with engine.connect() as conn:
            result = conn.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name IN ('career_applications', 'faqs', 'success_stories', 'press_releases', 'help_articles')
                ORDER BY table_name;
            """))
            
            tables = [row[0] for row in result]
            print(f"📋 Verified tables: {', '.join(tables)}")
            
        return True
        
    except Exception as e:
        print(f"❌ Error creating tables: {e}")
        return False

def insert_sample_data():
    """Insert sample data for testing and demonstration"""
    try:
        engine = create_engine(RAILWAY_POSTGRES_URL)
        Session = sessionmaker(bind=engine)
        session = Session()
        
        print("📝 Inserting sample data...")
        
        # Sample FAQs
        sample_faqs = [
            FAQ(
                question="How does HandMeHomes calculate cash flow for investment properties?",
                answer="Our advanced cash flow analysis considers rental income, property taxes, insurance, maintenance costs, property management fees, and mortgage payments. We use real-time market data to provide accurate projections that help you make informed investment decisions.",
                category="Investment Analysis",
                tags="cash flow, investment, analysis",
                order=1
            ),
            FAQ(
                question="What is the difference between ROI and cash-on-cash return?",
                answer="ROI (Return on Investment) measures the total return relative to the total investment cost, while cash-on-cash return focuses specifically on the annual cash flow relative to the cash you've invested. Both metrics are important for evaluating real estate investments.",
                category="Investment Metrics",
                tags="ROI, cash-on-cash, metrics",
                order=2
            ),
            FAQ(
                question="How accurate are the rent estimates provided by HandMeHomes?",
                answer="Our rent estimates are based on comprehensive market analysis using multiple data sources including MLS data, rental listings, and market trends. We update our algorithms regularly to ensure accuracy within 5-10% of actual market rates.",
                category="Rent Analysis",
                tags="rent, estimates, accuracy",
                order=3
            ),
            FAQ(
                question="Can I export my investment analysis reports?",
                answer="Yes! All analysis reports can be exported as PDF files. Premium subscribers can also export data in Excel format for further analysis and portfolio tracking.",
                category="Platform Features",
                tags="export, reports, PDF",
                order=4
            ),
            FAQ(
                question="What subscription plan do I need for ZIP code analysis?",
                answer="ZIP code analysis is available with our Starter plan and above. Free users can access basic property search features, while paid plans unlock advanced market analysis tools.",
                category="Subscription",
                tags="subscription, ZIP analysis, plans",
                order=5
            )
        ]
        
        # Sample Success Stories
        sample_stories = [
            SuccessStory(
                title="Building a Portfolio: Sarah's 3-Year Real Estate Journey",
                subtitle="How HandMeHomes helped build a sustainable investment portfolio",
                content="Sarah Johnson, a software engineer from Austin, used HandMeHomes to analyze over 150 properties before making her first investment. Using our cash flow analysis tools, she identified a duplex that would generate positive cash flow from day one. Over 3 years, she carefully acquired 3 properties and now generates $2,400 monthly in passive income while building equity.",
                author_name="Sarah Johnson",
                author_title="Software Engineer & Real Estate Investor",
                author_location="Austin, TX",
                investment_amount="$75,000 initial investment",
                roi_percentage="18% annual return over 3 years",
                property_type="Multi-family",
                location="Austin, TX",
                is_featured=True
            ),
            SuccessStory(
                title="Strategic Market Analysis Yields 15% Appreciation in 2 Years",
                subtitle="Professional investor credits HandMeHomes for strategic decision-making",
                content="David Rutherford, a seasoned real estate investor, used our market insights and ROI calculator to identify an undervalued property in an emerging neighborhood. The comprehensive analysis showed strong fundamentals and growth potential. After 2 years of ownership, the property appreciated 15% while generating consistent rental income.",
                author_name="David Rutherford",
                author_title="Real Estate Investor",
                author_location="Dallas, TX",
                investment_amount="$180,000",
                roi_percentage="15% appreciation + 6% annual cash flow",
                property_type="Single-family",
                location="Dallas, TX",
                is_featured=True
            ),
            SuccessStory(
                title="First-Time Investor Finds 8% Cash-on-Cash Return",
                subtitle="How HandMeHomes helped a teacher start her real estate journey",
                content="Jennifer Martinez, a teacher from Phoenix, used HandMeHomes to learn about real estate investing. Our investment metrics library helped her understand cap rates and cash flow analysis. She purchased her first rental property and now enjoys an 8% cash-on-cash return while learning the business.",
                author_name="Jennifer Martinez",
                author_title="Teacher & First-Time Investor",
                author_location="Phoenix, AZ",
                investment_amount="$45,000 down payment",
                roi_percentage="8% cash-on-cash return",
                property_type="Single-family",
                location="Phoenix, AZ",
                is_featured=True
            ),
            SuccessStory(
                title="Value-Add Strategy Creates 12% Annual Returns",
                subtitle="Contractor uses HandMeHomes to identify renovation opportunities",
                content="David Thompson, a contractor from Nashville, used our property analysis tools to identify a property with renovation potential. By analyzing comparable sales and market trends, he purchased a fixer-upper, completed strategic improvements, and now generates 12% annual returns through increased rent and property value.",
                author_name="David Thompson",
                author_title="Contractor & Real Estate Investor",
                author_location="Nashville, TN",
                investment_amount="$120,000 (purchase + renovations)",
                roi_percentage="12% annual return",
                property_type="Single-family",
                location="Nashville, TN",
                is_featured=True
            )
        ]
        
        # Sample Press Releases
        sample_press = [
            PressRelease(
                title="HandMeHomes Launches Advanced Investment Analysis Platform",
                subtitle="Revolutionary real estate investment tools now available to individual investors",
                content="HandMeHomes today announced the launch of its comprehensive real estate investment analysis platform, designed to democratize access to professional-grade investment tools. The platform combines advanced analytics, market insights, and user-friendly interfaces to help investors make data-driven decisions.",
                author="HandMeHomes Team",
                publication_date="2024-01-15",
                media_type="press_release"
            ),
            PressRelease(
                title="HandMeHomes Named Top Real Estate Tech Platform of 2024",
                subtitle="Industry recognition for innovative approach to investment analysis",
                content="HandMeHomes has been recognized as the top real estate technology platform of 2024 by Real Estate Tech Review. The platform's innovative approach to investment analysis and user experience has set new standards in the industry.",
                author="Real Estate Tech Review",
                publication_date="2024-03-20",
                media_type="media_coverage",
                external_link="https://example.com/article"
            )
        ]
        
        # Sample Help Articles
        sample_help = [
            HelpArticle(
                title="Getting Started with Investment Analysis",
                content="Learn how to use HandMeHomes' powerful investment analysis tools to evaluate real estate opportunities. This comprehensive guide covers everything from basic property search to advanced cash flow analysis.",
                category="Getting Started",
                subcategory="Investment Analysis",
                tags="beginner, analysis, tutorial",
                order=1
            ),
            HelpArticle(
                title="Understanding Cash Flow Analysis",
                content="Master the fundamentals of cash flow analysis for real estate investments. Learn how to calculate net operating income, cash-on-cash return, and other key metrics that drive investment decisions.",
                category="Investment Education",
                subcategory="Cash Flow",
                tags="cash flow, education, metrics",
                order=2
            )
        ]
        
        # Add all sample data
        session.add_all(sample_faqs)
        session.add_all(sample_stories)
        session.add_all(sample_press)
        session.add_all(sample_help)
        
        session.commit()
        print("✅ Sample data inserted successfully!")
        
        session.close()
        return True
        
    except Exception as e:
        print(f"❌ Error inserting sample data: {e}")
        return False

def main():
    """Main execution function"""
    print("🚀 HandMeHomes Career System & Content Management Setup")
    print("=" * 60)
    
    # Create tables
    if create_tables():
        # Insert sample data
        insert_sample_data()
        print("\n🎉 Setup completed successfully!")
        print("\n📋 Created tables:")
        print("  - career_applications (Job applications)")
        print("  - faqs (Frequently Asked Questions)")
        print("  - success_stories (Customer success stories)")
        print("  - press_releases (Press and media coverage)")
        print("  - help_articles (Help center content)")
        print("\n✨ Sample data has been inserted for testing.")
    else:
        print("❌ Setup failed. Please check the error messages above.")
        sys.exit(1)

if __name__ == "__main__":
    main() 