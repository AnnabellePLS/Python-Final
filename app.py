from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3

app = Flask(__name__)
DB_FILE = "database.db"

app.secret_key = "super_secret_crafting_key_change_me"

def get_db_connection():
    """Establishes a connection to the SQLite database."""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes clean database tables matching our exact design specs."""
    with get_db_connection() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
        ''')

        # Projects Table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                pattern_name TEXT,
                current_row INTEGER DEFAULT 0
            )
        ''')
        
        # Stash Table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS stash (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                brand TEXT NOT NULL,
                color TEXT NOT NULL,
                weight TEXT,
                quantity REAL
            )
        ''')
        
        # Patterns Table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS patterns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT,
                url_link TEXT,
                image_url TEXT
            )
        ''')
        conn.commit()

# --- PROJECTS ROUTE BLOCK ---

@app.route('/')
def index():
    """Main project tracking dashboard with forced login verification."""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    conn = get_db_connection()
    projects = conn.execute('SELECT * FROM projects').fetchall()
    conn.close()
    return render_template('index.html', projects=projects)

@app.route('/add_project', methods=['POST'])
def add_project():
    """Handles adding a new active project profile."""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    name = request.form['name']
    pattern = request.form['pattern_name']
    conn = get_db_connection()
    conn.execute('INSERT INTO projects (name, pattern_name) VALUES (?, ?)', (name, pattern))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/increment_row/<int:project_id>', methods=['POST'])
def increment_row(project_id):
    """Increments a project's live row counter by 1."""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    conn = get_db_connection()
    conn.execute('UPDATE projects SET current_row = current_row + 1 WHERE id = ?', (project_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/decrement_row/<int:project_id>', methods=['POST'])
def decrement_row(project_id):
    """Decrements a project's live row counter by 1, stopping at 0."""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    conn = get_db_connection()
    conn.execute('UPDATE projects SET current_row = MAX(0, current_row - 1) WHERE id = ?', (project_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/delete_project/<int:project_id>', methods=['POST'])
def delete_project(project_id):
    """Permanently deletes an active project from the tracker."""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    conn = get_db_connection()
    conn.execute('DELETE FROM projects WHERE id = ?', (project_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

# --- YARN STASH ROUTE BLOCK ---

@app.route('/stash', methods=['GET', 'POST'])
def stash():
    """Displays text inventory list with working backend search filters."""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    conn = get_db_connection()
    search_query = request.args.get('search', '')
    if search_query:
        query = "SELECT * FROM stash WHERE color LIKE ? OR brand LIKE ?"
        stash_items = conn.execute(query, (f'%{search_query}%', f'%{search_query}%')).fetchall()
    else:
        stash_items = conn.execute('SELECT * FROM stash').fetchall()
    conn.close()
    return render_template('stash.html', stash_items=stash_items, search_query=search_query)

@app.route('/add_stash', methods=['POST'])
def add_stash():
    """Handles adding a text-based yarn inventory log."""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    brand = request.form['brand']
    color = request.form['color']
    weight = request.form['weight']
    quantity = request.form['quantity']
    conn = get_db_connection()
    conn.execute('INSERT INTO stash (brand, color, weight, quantity) VALUES (?, ?, ?, ?)', (brand, color, weight, quantity))
    conn.commit()
    conn.close()
    return redirect(url_for('stash'))

@app.route('/edit_stash/<int:stash_id>', methods=['POST'])
def edit_stash(stash_id):
    """Processes inline row modifications for an existing stash entry."""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    brand = request.form['brand']
    color = request.form['color']
    weight = request.form['weight']
    quantity = request.form['quantity']
    
    conn = get_db_connection()
    conn.execute('''
        UPDATE stash 
        SET brand = ?, color = ?, weight = ?, quantity = ? 
        WHERE id = ?
    ''', (brand, color, weight, quantity, stash_id))
    conn.commit()
    conn.close()
    return redirect(url_for('stash'))

@app.route('/delete_stash/<int:stash_id>', methods=['POST'])
def delete_stash(stash_id):
    """Permanently drops a yarn item from the inventory catalog."""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    conn = get_db_connection()
    conn.execute('DELETE FROM stash WHERE id = ?', (stash_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('stash'))

# --- PATTERN GALLERY ROUTE BLOCK ---

@app.route('/patterns', methods=['GET', 'POST'])
def patterns():
    """Manages visual gallery grid cards collection."""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    conn = get_db_connection()
    if request.method == 'POST':
        title = request.form['title']
        category = request.form['category']
        url = request.form['url_link']
        img_url = request.form['image_url']
        if not img_url.strip():
            img_url = "https://pixabay.com"
        conn.execute('INSERT INTO patterns (title, category, url_link, image_url) VALUES (?, ?, ?, ?)', (title, category, url, img_url))
        conn.commit()
    patterns_list = conn.execute('SELECT * FROM patterns').fetchall()
    conn.close()
    return render_template('patterns.html', patterns=patterns_list)

@app.route('/edit_pattern/<int:pattern_id>', methods=['POST'])
def edit_pattern(pattern_id):
    """Processes modification updates for an existing pattern record."""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    title = request.form['title']
    category = request.form['category']
    url_link = request.form['url_link']
    image_url = request.form['image_url']
    if not image_url.strip():
        image_url = "https://pixabay.com"
    conn = get_db_connection()
    conn.execute('''
        UPDATE patterns 
        SET title = ?, category = ?, url_link = ?, image_url = ? 
        WHERE id = ?
    ''', (title, category, url_link, image_url, pattern_id))
    conn.commit()
    conn.close()
    return redirect(url_for('patterns'))

@app.route('/delete_pattern/<int:pattern_id>', methods=['POST'])
def delete_pattern(pattern_id):
    """Removes a saved pattern reference out of the grid catalog."""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    conn = get_db_connection()
    conn.execute('DELETE FROM patterns WHERE id = ?', (pattern_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('patterns'))

# --- USER AUTHENTICATION BLOCK ---

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Handles parsing credential checks to create logged-in sessions."""
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('index'))
        else:
            return "Invalid credentials. Please go back and try again."
            
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """Validates unique usernames and registers hashed entry data records."""
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        hashed_pw = generate_password_hash(password)
        
        conn = get_db_connection()
        try:
            conn.execute('INSERT INTO users (username, password_hash) VALUES (?, ?)', (username, hashed_pw))
            conn.commit()
        except sqlite3.IntegrityError:
            conn.close()
            return "That username is already taken! Please go back and select a unique identifier."
        conn.close()
        return redirect(url_for('login'))
    return render_template('signup.html')

@app.route('/logout')
def logout():
    """Clears the session browser memory to sign the active profile user out."""
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)