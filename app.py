from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from datetime import timedelta
import secrets
import smtplib
from email.message import EmailMessage

app = Flask(__name__)
app.secret_key = 'e1c89d50b8fb5041ea892eea5ae2fb6d'

app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(minutes=30)
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

@app.route('/')
def welcome():
    return render_template('welcome.html')

@app.route('/login', methods=['POST', 'GET'])
def login():
    if request.method == "POST":
        username_c = request.form.get('username')
        password_c = request.form.get('password')

        conn = sqlite3.connect('database.db') 
        curr = conn.cursor()
        curr.execute("SELECT id, password_hash FROM users WHERE username = ?", [username_c])
        row = curr.fetchone()
        curr.close()
        conn.close()

        if row:
            db_id = row[0]
            db_password = row[1]
            
            if check_password_hash(db_password, password_c):
                session['username'] = username_c
                session['user_id'] = db_id
                return redirect(url_for('chat'))
            else:
                return redirect(url_for('login', error='invalid'))
        else:
            return redirect(url_for('login', error='invalid'))

    error_type = request.args.get('error')
    error_message = None
    if error_type == 'invalid':
        error_message = "Incorrect password or username"  

    return render_template('login.html', error=error_message)     


@app.route('/logout')
def logout():
    session.pop('username', None)
    session.clear()
    return redirect(url_for('login'))

@app.route('/register', methods=['POST', 'GET'])
def register():
    if request.method == "POST":
        username = request.form.get('username')
        password = request.form.get('password')
        email = request.form.get('email')
        hashed_password = generate_password_hash(password)
        try:
            conn = sqlite3.connect('database.db') 
            curr = conn.cursor()
            curr.execute("""
                INSERT INTO users (username, email, password_hash) 
                VALUES (?, ?, ?)
            """, (username, email, hashed_password))
            conn.commit() 
            curr.close()   
            conn.close()
        except sqlite3.IntegrityError:
            return "username already exists"
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/message/<int:user_id>', methods=['GET'])
def message(user_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('database.db')
    curr = conn.cursor()
    curr.execute("SELECT message, id, sender_id, recever_id FROM messages_new WHERE id = ?", [user_id])
    row = curr.fetchone()
    curr.close()
    conn.close()
    
    if not row:
        return "Message not found", 404
        
    message_content = row[0]
    sender_id = row[2]
    recever_id = row[3]
    
    if session['user_id'] != sender_id and session['user_id'] != recever_id:
        return "Unauthorized access", 403
        
    return render_template('message.html', content=message_content)

@app.route('/send', methods=['POST', 'GET'])
def send():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    if request.method == "POST":
        username = request.form.get('username')
        sender_id = session.get('user_id')
        message = request.form.get('message')

        conn = sqlite3.connect('database.db')
        curr = conn.cursor()
        curr.execute("SELECT id FROM users WHERE username = ?", [username])
        row = curr.fetchone()
        curr.close()
        conn.close()

        if not row:
            return "username not found", 404
        else:
            conn = sqlite3.connect('database.db')
            curr = conn.cursor()
            recever_id = row[0]

            curr.execute("INSERT INTO messages_new(sender_id, recever_id, message) VALUES(?, ?, ?);", [sender_id, recever_id, message])
            conn.commit() 
            curr.close()
            conn.close()
            
            return redirect(url_for('home'))
            
    return render_template('send.html')

@app.route('/chat')
def chat():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('database.db')
    curr = conn.cursor()
    # Exclude the logged-in user from the user list sidebar
    curr.execute("SELECT id, username FROM users WHERE id != ?", [session['user_id']])
    user_rows = curr.fetchall()
    curr.close()
    conn.close()

    # Render template with an empty chat context initially
    return render_template('chat.html', users=user_rows, chat_user="Select a chat to begin", messages=[], current_user=session['user_id'])

@app.route('/chat/<int:user_id>', methods=['POST', 'GET'])
def chatmain(user_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    current_user = session.get('user_id')

    # Handle incoming messages
    if request.method == "POST":
        message_text = request.form.get('message')
        if message_text:
            conn = sqlite3.connect('database.db')
            curr = conn.cursor()
            curr.execute("INSERT INTO messages_new(sender_id, recever_id, message) VALUES(?, ?, ?);", [current_user, user_id, message_text])
            conn.commit()
            curr.close()
            conn.close()
        return redirect(url_for('chatmain', user_id=user_id))

    # GET Request: Fetch Sidebar details, active user details, and structural messaging blocks
    conn = sqlite3.connect('database.db')
    curr = conn.cursor()
    
    # 1. Fetch user lists (excluding yourself)
    curr.execute("SELECT id, username FROM users WHERE id != ?", [current_user])
    user_rows = curr.fetchall()
    
    # 2. Get active messaging target username
    curr.execute("SELECT username FROM users WHERE id = ?", [user_id])
    target_user_row = curr.fetchone()
    chat_username = target_user_row[0] if target_user_row else "Unknown User"
    
    # 3. Retrieve mutual message sequences between current logged-in user and targets
    curr.execute("""
        SELECT sender_id, recever_id, message 
        FROM messages_new 
        WHERE (sender_id = ? AND recever_id = ?) 
           OR (sender_id = ? AND recever_id = ?)
        ORDER BY id ASC
    """, (current_user, user_id, user_id, current_user))
    
    message_rows = curr.fetchall()
    
    # Transform row details into objects matching the custom Jinja template properties (.sender_id and .message)
    messages = []
    for msg in message_rows:
        messages.append({
            'sender_id': msg[0],
            'recever_id': msg[1],
            'message': msg[2]
        })
        
    curr.close()
    conn.close()

    return render_template(
        'chat.html', 
        users=user_rows, 
        chat_user=chat_username, 
        messages=messages, 
        current_user=current_user
    )

if __name__ == '__main__':
    app.run(debug=True)


