# HomeHarvest Deployment Guide

## Quick Setup for New Devices

### 1. Clone the Repository
```bash
git clone https://github.com/MatthewPagoria/pythonProject.git
cd pythonProject
```

### 2. Set Up Python Environment
```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# On macOS/Linux:
source .venv/bin/activate
# On Windows:
.venv\Scripts\activate
```

### 3. Install Dependencies
```bash
# Install with Poetry (preferred)
pip install poetry
poetry install

# OR install with pip
pip install -r MYTOOL/webapp/requirements.txt
pip install -r MYTOOL/webapp/requirements_infrastructure.txt
```

### 4. Configure Environment Variables
```bash
# Copy the template
cp .env.example .env

# Edit .env with your actual values
# Most importantly, add your OpenAI API key:
# OPENAI_API_KEY=your_actual_api_key_here
```

### 5. Run the Application
```bash
cd MYTOOL/webapp
python app.py
```

The application will start and show network URLs for both local and remote access.

### 6. Automatic Setup Complete! 

The application will automatically install enhanced scraper components on Windows when needed.

**Test the enhanced scraper:**
- Visit http://localhost:5000/api/scraper/enhanced-status
- Visit http://localhost:5000/api/scraper/test-windows

The app automatically handles:
- Installing Selenium and Playwright if needed on Windows
- Downloading browser binaries
- Graceful fallback to standard scraper if installation fails
- Network access configuration for multi-device usage

### 7. Network Access (Mac to Windows)

The app automatically configures network access so you can:
- **Run on Mac, access from Windows**: Start the app on your Mac and access it from your Windows desktop browser
- **Local access**: Use `http://localhost:5001` on the host machine
- **Network access**: Use the provided IP address (e.g., `http://192.168.1.100:5001`) from other devices

**Example startup showing network URLs:**
```
🌐 Access your HandMeHomes application at:
   👉 http://localhost:5001 (on this Mac)
   👉 http://192.168.1.100:5001 (from other devices on your network)

🖥️ From your Windows desktop, use: http://192.168.1.100:5001
```

## Troubleshooting

### Port Already in Use
If you get "Address already in use" error, either:
- Kill the existing process: `lsof -ti:5000 | xargs kill -9`
- Or run on different port: `python app.py --port 5001`

### Missing Dependencies
If you get import errors, ensure all requirements are installed:
```bash
pip install -r MYTOOL/webapp/requirements.txt
pip install -r MYTOOL/webapp/requirements_infrastructure.txt
```

### Environment Variables
Make sure your .env file contains at minimum:
- OPENAI_API_KEY (required for AI analysis features)
- SECRET_KEY (for Flask sessions)

### Scraping Issues (403 Errors)

If you encounter 403 errors or rate limiting from realtor.com:

1. **Automatic Enhancement**: The app automatically installs enhanced scraper components on Windows
2. **Check Scraper Status**: Visit `/api/scraper/enhanced-status` to verify capabilities  
3. **Test Windows Compatibility**: Visit `/api/scraper/test-windows` to test functionality
4. **Restart App**: If installation failed, restart the app to retry auto-installation

The enhanced scraper automatically includes:
- Advanced browser fingerprinting
- Session rotation  
- Human behavior simulation
- Browser automation fallback (auto-installed on Windows)
- Adaptive error recovery

**No manual setup required!** Just run `python app.py` on Windows.

## Project Structure
- `MYTOOL/webapp/` - Main Flask application
- `MYTOOL/homeharvester_user_input.py` - Core analysis logic
- `MYTOOL/webapp/templates/` - HTML templates
- `MYTOOL/webapp/static/` - CSS, JS, and images
- `pythonproject/` - Additional analysis tools and graphs
