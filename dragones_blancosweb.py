from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3

app = Flask(__name__)
app.secret_key = 'tu_clave_secreta_aqui'  # Cambia esto

# Base de datos (igual que antes)
def init_db():
    conn = sqlite3.connect('dragones.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        username TEXT,
        email TEXT UNIQUE,
        password TEXT,
        role TEXT DEFAULT 'user'
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS ads (
        id INTEGER PRIMARY KEY,
        content TEXT,
        admin_id INTEGER
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS purchases (
        id INTEGER PRIMARY KEY,
        user_id INTEGER,
        item TEXT,
        cost REAL,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY,
        name TEXT,
        image TEXT,
        benefits TEXT,
        description TEXT,
        price REAL,
        admin_id INTEGER,
        FOREIGN KEY(admin_id) REFERENCES users(id)
    )''')
    conn.commit()
    conn.close()

init_db()

# Funciones auxiliares (iguales que antes, con nueva para usuarios con gasto)
def get_user(email):
    conn = sqlite3.connect('dragones.db')
    c = conn.cursor()
    c.execute('SELECT * FROM users WHERE email = ?', (email,))
    user = c.fetchone()
    conn.close()
    return user

def add_user(username, email, password, role='user'):
    hashed_password = generate_password_hash(password)
    conn = sqlite3.connect('dragones.db')
    c = conn.cursor()
    c.execute('INSERT INTO users (username, email, password, role) VALUES (?, ?, ?, ?)',
              (username, email, hashed_password, role))
    conn.commit()
    conn.close()

def update_role(email, role):
    conn = sqlite3.connect('dragones.db')
    c = conn.cursor()
    c.execute('UPDATE users SET role = ? WHERE email = ?', (role, email))
    conn.commit()
    conn.close()

def get_ads():
    conn = sqlite3.connect('dragones.db')
    c = conn.cursor()
    c.execute('SELECT content FROM ads')
    ads = [row[0] for row in c.fetchall()]
    conn.close()
    return ads

def add_ad(content, admin_id):
    conn = sqlite3.connect('dragones.db')
    c = conn.cursor()
    c.execute('INSERT INTO ads (content, admin_id) VALUES (?, ?)', (content, admin_id))
    conn.commit()
    conn.close()

def get_total_spent(user_id):
    conn = sqlite3.connect('dragones.db')
    c = conn.cursor()
    c.execute('SELECT SUM(cost) FROM purchases WHERE user_id = ?', (user_id,))
    total = c.fetchone()[0] or 0
    conn.close()
    return total

def search_users(query):
    conn = sqlite3.connect('dragones.db')
    c = conn.cursor()
    if query.lower() in ['user', 'moderator', 'admin']:
        c.execute('SELECT username, email, role FROM users WHERE role = ?', (query.lower(),))
    elif 'dragones' in query.lower() or 'blancos' in query.lower() or 'dragon' in query.lower() or 'blanco' in query.lower():
        c.execute('SELECT username, email, role FROM users WHERE username LIKE ? OR email LIKE ?', ('%' + query + '%', '%' + query + '%'))
    else:
        results = []
        conn.close()
        return results
    results = c.fetchall()
    conn.close()
    return results

def get_products():
    conn = sqlite3.connect('dragones.db')
    c = conn.cursor()
    c.execute('SELECT * FROM products')
    products = c.fetchall()
    conn.close()
    return products

def add_product(name, image, benefits, description, price, admin_id):
    conn = sqlite3.connect('dragones.db')
    c = conn.cursor()
    c.execute('INSERT INTO products (name, image, benefits, description, price, admin_id) VALUES (?, ?, ?, ?, ?, ?)',
              (name, image, benefits, description, price, admin_id))
    conn.commit()
    conn.close()

def update_product(product_id, name, image, benefits, description, price):
    conn = sqlite3.connect('dragones.db')
    c = conn.cursor()
    c.execute('UPDATE products SET name = ?, image = ?, benefits = ?, description = ?, price = ? WHERE id = ?',
              (name, image, benefits, description, price, product_id))
    conn.commit()
    conn.close()

def delete_product(product_id):
    conn = sqlite3.connect('dragones.db')
    c = conn.cursor()
    c.execute('DELETE FROM products WHERE id = ?', (product_id,))
    conn.commit()
    conn.close()

# Nueva función: obtener usuarios con gasto total
def get_users_with_spent():
    conn = sqlite3.connect('dragones.db')
    c = conn.cursor()
    c.execute('''
        SELECT u.username, u.email, u.role, COALESCE(SUM(p.cost), 0) as total_spent
        FROM users u
        LEFT JOIN purchases p ON u.id = p.user_id
        GROUP BY u.id
    ''')
    users = c.fetchall()
    conn.close()
    return users

# Rutas (iguales que antes, con data extra en admin)
@app.route('/')
def index():
    ads = get_ads()
    user = None
    if 'user_id' in session:
        conn = sqlite3.connect('dragones.db')
        c = conn.cursor()
        c.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],))
        user = c.fetchone()
        conn.close()
    return render_template('index.html', ads=ads, user=user)

@app.route('/search', methods=['GET', 'POST'])
def search():
    results = []
    if request.method == 'POST':
        query = request.form['query']
        if 'user_id' in session:
            conn = sqlite3.connect('dragones.db')
            c = conn.cursor()
            c.execute('SELECT role FROM users WHERE id = ?', (session['user_id'],))
            role = c.fetchone()[0]
            conn.close()
            if role == 'admin':
                results = search_users(query)
            else:
                flash('No tienes permisos para buscar usuarios.')
        else:
            flash('Debes iniciar sesión.')
    return render_template('search.html', results=results)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = get_user(email)
        if user and check_password_hash(user[3], password):
            session['user_id'] = user[0]
            return redirect(url_for('index'))
        else:
            flash('Credenciales incorrectas.')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        if email in ['lyviongamerinfo@gmail.com', 'otro_admin@gmail.com']:
            add_user(username, email, password, role='admin')
            flash('Registrado como admin.')
        else:
            add_user(username, email, password, role='user')
            flash('Registrado como usuario.')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/admin', methods=['GET', 'POST'])
def admin_panel():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    conn = sqlite3.connect('dragones.db')
    c = conn.cursor()
    c.execute('SELECT role FROM users WHERE id = ?', (session['user_id'],))
    role = c.fetchone()[0]
    conn.close()
    if role != 'admin':
        return 'Acceso denegado.'
    products = get_products()
    users_with_spent = get_users_with_spent()  # Nueva data
    if request.method == 'POST':
        action = request.form['action']
        if action == 'make_admin':
            email = request.form['email']
            update_role(email, 'admin')
        elif action == 'remove_admin':
            email = request.form['email']
            update_role(email, 'user')
        elif action == 'make_moderator':
            email = request.form['email']
            update_role(email, 'moderator')
        elif action == 'add_ad':
            add_ad(request.form['ad_content'], session['user_id'])
        elif action == 'add_product':
            add_product(request.form['name'], request.form['image'], request.form['benefits'], request.form['description'], float(request.form['price']), session['user_id'])
        elif action == 'edit_product':
            update_product(int(request.form['product_id']), request.form['name'], request.form['image'], request.form['benefits'], request.form['description'], float(request.form['price']))
        elif action == 'delete_product':
            delete_product(int(request.form['product_id']))
    return render_template('admin_panel.html', products=products, users_with_spent=users_with_spent)

@app.route('/categories')
def categories():
    return render_template('categories.html')

@app.route('/store')
def store():
    products = get_products()
    return render_template('store.html', products=products)

@app.route('/purchase', methods=['GET', 'POST'])
def purchase():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        item = request.form['item']
        cost = float(request.form['cost'])
        conn = sqlite3.connect('dragones.db')
        c = conn.cursor()
        c.execute('INSERT INTO purchases (user_id, item, cost) VALUES (?, ?, ?)', (session['user_id'], item, cost))
        if cost > 10:
            update_role(get_user_by_id(session['user_id'])[2], 'moderator')
        conn.commit()
        conn.close()
        flash('Compra realizada.')
    total_spent = get_total_spent(session['user_id'])
    return render_template('purchase.html', total_spent=total_spent)

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)
