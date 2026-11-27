import sys
import os

# Add your project directory to sys.path
project_home = '/home/YOUR_USERNAME/AI-Code-Analyzer'
if project_home not in sys.path:
    sys.path.insert(0, project_home)

# Load environment variables
from dotenv import load_dotenv
load_dotenv(os.path.join(project_home, '.env'))

# Import Flask app
from run import app as application
