"""
WSGI entry point for deploying on PythonAnywhere.

On PythonAnywhere, go to the "Web" tab -> your web app -> "WSGI configuration
file" and replace its content with (or import from) this file:

    import sys
    path = '/home/YOURUSERNAME/gtti'          # path to this project folder
    if path not in sys.path:
        sys.path.insert(0, path)

    from wsgi import application

Before first request, open a Bash console on PythonAnywhere and run:

    cd ~/gtti
    pip install --user -r requirements.txt
    python3 -c "from db import init_database; init_database()"

Also set your MySQL credentials as environment variables in the WSGI file,
or edit config.py directly with the values shown on your PythonAnywhere
"Databases" tab (host is usually YOURUSERNAME.mysql.pythonanywhere-services.com).
"""
from app import app as application

if __name__ == "__main__":
    application.run()
