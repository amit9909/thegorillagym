from flask import Flask, render_template, request, redirect, flash, url_for, session
from flask_mysqldb import MySQL
from flask_mail import Mail, Message
from werkzeug.security import generate_password_hash, check_password_hash
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import smtplib
import os

app = Flask(__name__)

# --- ZAROORI CHANGE: LIVE MYSQL CONFIGURATION ---
# NOTE: Replace 'thegorillagym' with your actual PythonAnywhere username if different.
# NOTE: Replace 'YOUR_MYSQL_PASSWORD' with the password you set in the Databases tab.
app.config['MYSQL_HOST'] = 'thegorillagym.mysql.pythonanywhere-services.com'
app.config['MYSQL_USER'] = 'thegorillagym'
app.config['MYSQL_PASSWORD'] = '@ItBitc6750625' # <--- YAHAN PASSWORD DAALIYE
app.config['MYSQL_DB'] = 'thegorillagym$gymdefault' # <--- YAHAN DB NAME, syntax: username$dbname
mysql = MySQL(app)

# Mail Configuration (Yehi settings rehne denge)
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'thegorillagymbrh@gmail.com'
app.config['MAIL_PASSWORD'] = 'olkrjomoehsyurjr'  # Gmail App Password
mail = Mail(app)

app.secret_key = 'your_secret_key'

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/about')
def about():
    cur = mysql.connection.cursor()
    try:
        cur.execute("SELECT * FROM trainers")
        trainers = cur.fetchall()
    except:
        trainers = []
    cur.close()
    return render_template('about.html', trainers=trainers)

@app.route('/membership')
def membership():
    return render_template('membership.html')

@app.route('/gallery')
def gallery():
    image_folder = os.path.join(app.static_folder, 'images')
    images = [img for img in os.listdir(image_folder) if img.lower().endswith(('.png', '.jpg', '.jpeg', '.gif'))]
    return render_template('gallery.html', images=images)

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        message = request.form['message']

        cur = mysql.connection.cursor()
        try:
            cur.execute("INSERT INTO contacts (name, email, message) VALUES (%s, %s, %s)", (name, email, message))
            mysql.connection.commit()
            flash('Message sent successfully!')
        except Exception as err:
            flash(f"Error: {err}")
        cur.close()
        return redirect(url_for('contact'))

    return render_template('contact.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cur.fetchone()
        cur.close()
        if user and check_password_hash(user[3], password):
            session['user'] = user[1]
            session['user_id'] = user[0]
            session['is_admin'] = user[4]
            return redirect('/dashboard')
        else:
            flash('Invalid credentials')
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])
        cur = mysql.connection.cursor()
        try:
            cur.execute("INSERT INTO users (name, email, password) VALUES (%s, %s, %s)", (name, email, password))
            mysql.connection.commit()
            flash('Signup successful. Please log in.')
            return redirect('/login')
        except Exception as err:
            flash(f"Error: {err}")
        cur.close()
    return render_template('signup.html')

@app.route('/dashboard')
def dashboard():
    if 'user' in session:
        return render_template('dashboard.html', user=session['user'])
    return redirect('/login')

@app.route('/schedule')
def schedule():
    return render_template('schedule.html')

@app.route('/admin')
def admin():
    if 'user_id' not in session:
        return redirect('/login')

    cur = mysql.connection.cursor()
    cur.execute("SELECT is_admin FROM users WHERE id = %s", (session['user_id'],))
    result = cur.fetchone()

    if not result or result[0] != 1:
        flash("Access denied. Admins only.")
        cur.close()
        return redirect('/dashboard')

    cur.execute("SELECT * FROM users")
    members = cur.fetchall()
    cur.execute("SELECT * FROM contacts ORDER BY id DESC")
    messages = cur.fetchall()
    cur.close()

    return render_template('admin.html', members=members, messages=messages)

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

@app.route('/fitness_chart')
def fitness_chart():
    if 'user_id' not in session:
        return redirect('/login')

    cur = mysql.connection.cursor()

    cur.execute("SELECT plan FROM users WHERE id = %s", (session['user_id'],))
    user_plan = cur.fetchone()

    if not user_plan:
        flash('No plan assigned.')
        return redirect('/dashboard')

    # Fetch all 3 plans regardless of user plan
    cur.execute("SELECT day, exercise FROM fitness_plans WHERE plan_type = 'basic'")
    basic_schedule = cur.fetchall()

    cur.execute("SELECT day, exercise FROM fitness_plans WHERE plan_type = 'standard'")
    standard_schedule = cur.fetchall()

    cur.execute("SELECT day, exercise FROM fitness_plans WHERE plan_type = 'premium'")
    premium_schedule = cur.fetchall()

    cur.close()

    return render_template("fitness_chart.html",
                           basic_schedule=basic_schedule,
                           standard_schedule=standard_schedule,
                           premium_schedule=premium_schedule)
     
@app.route('/delete_message/<int:msg_id>', methods=['POST'])
def delete_message(msg_id):
    if 'user_id' not in session:
        return redirect('/login')

    cur = mysql.connection.cursor()
    cur.execute("SELECT is_admin FROM users WHERE id = %s", (session['user_id'],))
    result = cur.fetchone()
    if not result or result[0] != 1:
        flash("Access denied.")
        cur.close()
        return redirect('/dashboard')

    try:
        cur.execute("DELETE FROM contacts WHERE id = %s", (msg_id,))
        mysql.connection.commit()
        flash("Message deleted successfully.")
    except Exception as err:
        flash(f"Error deleting message: {err}")
    cur.close()
    return redirect('/admin')

@app.route('/send_reply', methods=['POST'])
def send_reply():
    to_email = request.form['email']
    subject = request.form['subject']
    message_body = request.form['message']

    from_email = 'thegorillagymbrh@gmail.com'
    password = 'olkrjomoehsyurjr'  # Use Gmail App Password

    msg = MIMEMultipart()
    msg['From'] = from_email
    msg['To'] = to_email
    msg['Subject'] = subject
    msg.attach(MIMEText(message_body, 'plain'))

    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(from_email, password)
        server.sendmail(from_email, to_email, msg.as_string())
        server.quit()

        # ✅ SHOW SUCCESS POPUP
        flash("Reply sent successfully!", "success")

    except Exception as e:
        print(f"Error sending email: {e}")
        flash("Failed to send reply.", "danger")

    # ✅ REDIRECT BACK TO ADMIN PAGE
    return redirect('/admin')


@app.route('/delete_member/<int:member_id>', methods=['POST'])
def delete_member(member_id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM users WHERE id = %s", (member_id,))
    mysql.connection.commit()
    cur.close()
    flash("Member deleted successfully!", "success")
    return redirect('/admin')

# --- ZAROORI CHANGE: Aapko 'debug=True' hataana hoga ---
if __name__ == '__main__':
    app.run()