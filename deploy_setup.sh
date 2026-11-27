#!/bin/bash
# PythonAnywhere Setup Script for AI Code Analyzer
# Run this in PythonAnywhere Bash console

echo "=== Step 1: Cloning Repository ==="
cd ~
git clone https://github.com/Reena-Kowsar-Shaik/AI-Code-Analyzer.git
cd AI-Code-Analyzer

echo "=== Step 2: Creating Virtual Environment ==="
python3 -m venv venv
source venv/bin/activate

echo "=== Step 3: Installing Dependencies ==="
pip install -r requirements.txt

echo "=== Step 4: Setup Complete ==="
echo ""
echo "NEXT STEPS:"
echo "1. Go to Databases tab -> Create MySQL database"
echo "2. Create .env file with your database credentials"
echo "3. Run: source venv/bin/activate && flask --app run db upgrade"
echo "4. Go to Web tab -> Add web app -> Manual config -> Python 3.11"
echo "5. Set source code path and virtualenv path"
echo "6. Edit WSGI file"
echo "7. Click Reload"
echo ""
echo "Done! Your app will be live at https://YOUR_USERNAME.pythonanywhere.com"
