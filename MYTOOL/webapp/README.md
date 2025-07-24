# HomeHarvest Web Application

A comprehensive real estate investment analysis tool that provides detailed property analysis, financial metrics, and future projections.

## Features

### User Authentication
- **Account System**: User registration, login, and password reset functionality
- **User Profiles**: View and manage your user profile information
- **Saved Properties**: Save and manage your analyzed properties
- **Security Features**: Password hashing, CSRF protection, and rate limiting

### Property Analysis
- **Property Overview**: Detailed information about the property including address, price, bedrooms, bathrooms, square footage, and more.
- **Financial Summary**: Monthly rent, mortgage payment, expenses, and cash flow calculations.
- **Investment Metrics**: Annual cash flow, cash on cash return, DSCR ratio, and loan qualification.
- **Rent Estimate**: Estimated rent based on comparable properties with detailed breakdown.
- **Future Projections**: 5-year and 10-year projections for property value, rent, and equity.
- **Break-Even Analysis**: Rent needed to break even, achieve specific returns, and qualify for DSCR loans.
- **AI Investment Analysis**: AI-powered risk assessment and investment recommendations.

### Interactive UI
- **Dropdown Menus**: Expandable sections for detailed information on expenses, comparable properties, and more.
- **Interactive Charts**: Visual representations of property value vs. loan balance, rent growth, expense breakdown, and cash return by down payment.
- **Responsive Design**: Optimized for all screen sizes from mobile to desktop.
- **Modern Interface**: Clean, intuitive design with color-coded metrics for easy interpretation.

### Technical Features
- **Flask Backend**: Robust Python-based web server with error handling and API endpoints.
- **Chart.js Integration**: Interactive, responsive charts for data visualization.
- **Error Pages**: Custom 404 and 500 error pages for better user experience.
- **API Endpoint**: JSON API for programmatic access to property analysis.

## Usage

### Authentication

1. Register a new account or log in with existing credentials
2. View your profile information and saved properties
3. Change your password if needed

### Property Analysis

1. Enter a property address in the search bar
2. Click "Analyze Property" to run the analysis
3. View the comprehensive property analysis with interactive charts and detailed metrics
4. Use dropdown menus to explore detailed information about expenses, comparable properties, and more
5. Click "Save Property" to save the analysis to your account
6. View and manage your saved properties from the "Saved Properties" page

## Technical Details

### Backend
- **Flask**: Web framework for serving the application
- **Python**: Core analysis logic in homeharvester_user_input.py
- **OpenAI**: AI-powered analysis and recommendations

### Frontend
- **HTML/CSS/JavaScript**: Core web technologies
- **Chart.js**: Interactive data visualization
- **Font Awesome**: Icons for improved UI
- **Google Fonts**: Typography with Inter and Fira Code fonts

## Installation

1. Clone the repository
2. Install dependencies using one of these methods:
   - Run the installation script: `python install_dependencies.py`
   - Or manually install: `pip install -r requirements.txt`
3. Initialize the database: `python init_db.py`
4. Run the application: `python app.py`
5. Access the application at http://localhost:5001

> **Note:** If you encounter an error about missing 'email_validator', you have several options to fix it:
> - Run the full installation script: `python install_dependencies.py`
> - Run the email validator installation script: `python install_email_validator.py`
> - Manually install the package: `pip install email-validator==2.0.0`

### Default Admin Account

After initializing the database, a default admin account is created:
- Username: admin
- Email: admin@example.com
- Password: admin123

**Important:** Change the default admin password after first login for security.

## API Usage

The application provides a JSON API endpoint for programmatic access:

```
POST /api/property
Content-Type: application/json

{
  "address": "123 Main St, City, State"
}
```

The response will contain the complete property analysis in JSON format.
