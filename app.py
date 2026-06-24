"""
CodeAlpha URL Shortener - Flask Application
A simple URL shortener that generates short codes for long URLs
and redirects users when they visit the short URL.
"""

from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
import string
import random
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'codealpha-url-shortener-secret-key'

# Database file path
DATABASE = 'urls.db'


def get_db():
    """Connect to the SQLite database."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row  # So we can access columns by name
    return conn


def init_db():
    """Create the urls table if it doesn't exist."""
    conn = get_db()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS urls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            original_url TEXT NOT NULL,
            short_code TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL,
            clicks INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()


def generate_short_code(length=6):
    """Generate a random short code using letters and digits."""
    characters = string.ascii_letters + string.digits
    short_code = ''.join(random.choice(characters) for _ in range(length))
    return short_code


@app.route('/')
def index():
    """Homepage - show the form and list of all shortened URLs."""
    conn = get_db()
    urls = conn.execute(
        'SELECT * FROM urls ORDER BY created_at DESC'
    ).fetchall()
    conn.close()
    return render_template('index.html', urls=urls)


@app.route('/shorten', methods=['POST'])
def shorten_url():
    """Accept a long URL and create a short version."""
    original_url = request.form.get('original_url', '').strip()

    # Basic validation
    if not original_url:
        flash('Please enter a URL!', 'error')
        return redirect(url_for('index'))

    # Add http:// if no protocol is given
    if not original_url.startswith(('http://', 'https://')):
        original_url = 'https://' + original_url

    conn = get_db()

    # Check if this URL was already shortened
    existing = conn.execute(
        'SELECT short_code FROM urls WHERE original_url = ?',
        (original_url,)
    ).fetchone()

    if existing:
        flash(f'This URL was already shortened!', 'info')
        conn.close()
        return redirect(url_for('index'))

    # Generate a unique short code
    short_code = generate_short_code()
    while conn.execute(
        'SELECT id FROM urls WHERE short_code = ?', (short_code,)
    ).fetchone():
        short_code = generate_short_code()

    # Save to database
    created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    conn.execute(
        'INSERT INTO urls (original_url, short_code, created_at) VALUES (?, ?, ?)',
        (original_url, short_code, created_at)
    )
    conn.commit()
    conn.close()

    flash('URL shortened successfully!', 'success')
    return redirect(url_for('index'))


@app.route('/<short_code>')
def redirect_to_url(short_code):
    """Redirect the user to the original URL when they visit a short URL."""
    conn = get_db()
    url_data = conn.execute(
        'SELECT original_url FROM urls WHERE short_code = ?',
        (short_code,)
    ).fetchone()

    if url_data is None:
        flash('Short URL not found!', 'error')
        conn.close()
        return redirect(url_for('index'))

    # Increase the click count
    conn.execute(
        'UPDATE urls SET clicks = clicks + 1 WHERE short_code = ?',
        (short_code,)
    )
    conn.commit()
    conn.close()

    return redirect(url_data['original_url'])


@app.route('/delete/<int:url_id>', methods=['POST'])
def delete_url(url_id):
    """Delete a shortened URL."""
    conn = get_db()
    conn.execute('DELETE FROM urls WHERE id = ?', (url_id,))
    conn.commit()
    conn.close()
    flash('URL deleted successfully!', 'success')
    return redirect(url_for('index'))


# Initialize the database when the app starts
init_db()

if __name__ == '__main__':
    app.run(debug=True, port=5000)
