# 🏠 HandMeHomes Real Estate Analysis Platform

[![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-Latest-green.svg)](https://flask.palletsprojects.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> **Professional-grade real estate investment analysis platform with comprehensive property valuation, financial projections, and market analysis tools.**

## 🚀 Features

### 🏡 Property Analysis
- **Multi-Method Valuation**: Sales comparison, income approach, cost approach, and market value per sqft
- **Comparable Properties**: Distance-based property comparisons with detailed metrics
- **Market Analysis**: Comprehensive market pressure and saturation analysis

### 💰 Financial Analysis
- **Investment Projections**: 30-year buy & hold financial forecasting
- **DSCR Calculations**: Debt Service Coverage Ratio analysis for loan qualification
- **Tax Benefits**: Detailed depreciation and tax deduction calculations
- **Sensitivity Analysis**: Multiple scenario planning with dynamic inputs

### 🎨 Modern UI/UX
- **Purple-Themed Design**: Professional, consistent branding
- **Responsive Layout**: Optimized for desktop, tablet, and mobile
- **Interactive Charts**: Dynamic financial visualizations
- **Real-time Updates**: Live calculation updates

### 🔒 Security & Architecture
- **Enterprise Security**: XSS protection, input validation, CSRF protection
- **Modular Architecture**: Microservices-based design with clean separation
- **Production Ready**: Comprehensive logging, error handling, and monitoring
- **API Integration**: OpenAI, RentCast, and HomeHarvest APIs

## 🛠️ Quick Start

### Prerequisites
- Python 3.12+
- Git
- OpenAI API key

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/MatthewPagoria/HandMeHomes.git
cd HandMeHomes
```

2. **Set up environment**
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r MYTOOL/webapp/requirements.txt
```

4. **Configure environment**
```bash
cp .env.example .env
# Edit .env with your OpenAI API key
```

5. **Run the application**
```bash
cd MYTOOL/webapp
python app.py
```

🪟 **Windows users**: Enhanced anti-detection scraper components install automatically!

Visit `http://localhost:5000` to access the platform.

## 📁 Project Structure

```
HandMeHomes/
├── MYTOOL/
│   ├── webapp/                 # Main Flask application
│   │   ├── controllers/        # Route controllers
│   │   ├── services/          # Business logic services
│   │   ├── templates/         # HTML templates
│   │   ├── static/           # CSS, JS, images
│   │   └── core/             # Security & logging
│   └── homeharvester_user_input.py  # Core analysis engine
├── homeharvest/              # Property scraping library
├── pythonproject/            # Analysis tools & graphs
└── docs/                     # Documentation
```

## 🧪 Features Demo

### Property Valuation
- Multiple valuation methods with confidence scoring
- Comparable properties with distance calculations
- Interactive market analysis and projections

### Financial Projections
- 30-year cash flow projections
- Tax benefit calculations
- Investment scenario modeling

### Modern UI
- Purple-themed professional design
- Responsive charts and visualizations
- Real-time calculation updates

## 🔧 Configuration

### Environment Variables
```env
OPENAI_API_KEY=your_openai_api_key_here
FLASK_ENV=development
SECRET_KEY=your_secret_key_here
RENTCAST_API_KEY=configured_automatically  # RentCast API already configured
```

### Deployment Options
- **Local Development**: `python app.py`
- **Docker**: `docker-compose up`
- **Production**: See [DEPLOYMENT.md](DEPLOYMENT.md)

## 📚 Documentation

- [Deployment Guide](DEPLOYMENT.md) - Complete setup instructions
- [Infrastructure Overview](MYTOOL/webapp/INFRASTRUCTURE_README.md) - Architecture details
- [API Documentation](MYTOOL/webapp/README.md) - Endpoint references

## 🛡️ Security Features

- **Input Validation**: Comprehensive XSS and injection protection
- **Authentication**: Secure user management system
- **API Security**: Rate limiting and secure API key management
- **Error Handling**: Production-grade error management

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## �� Acknowledgments

- **HomeHarvest API** for property data
- **OpenAI** for AI-powered analysis
- **RentCast** for rental comparables
- **Flask** ecosystem for the web framework

---

<div align="center">
<b>Built with ❤️ for real estate investors and professionals</b>
</div>
