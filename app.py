# app.py — ФИНАЛЬНЫЙ, 100% РАБОЧИЙ — КОПИРУЙ ПОЛНОСТЬЮ!
import os
from flask import Flask, render_template, redirect, url_for, flash, request, session, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user, UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import pandas as pd
from fpdf import FPDF
import io
from pathlib import Path

# ПУТЬ К ПАПКЕ ПРОЕКТА
BASE_DIR = Path(__file__).resolve().parent

app = Flask(__name__)
app.config['SECRET_KEY'] = 'vzaimopomosch_2025'
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{BASE_DIR}/database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# ТЕМА (СВЕТЛАЯ/ТЁМНАЯ)
@app.before_request
def before_request():
    session.setdefault('theme', 'dark')
    if request.args.get('theme') in ['light', 'dark']:
        session['theme'] = request.args.get('theme')

# МОДЕЛИ
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), default='receiver')  # receiver / donor
    requests = db.relationship('Request', backref='author', lazy=True)

class Request(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    target_amount = db.Column(db.Integer, default=0)
    collected = db.Column(db.Integer, default=0)
    date_created = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    status = db.Column(db.String(30), default='active')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# СОЗДАНИЕ БАЗЫ И АДМИНА — РАБОТАЕТ ВЕЗДЕ!
with app.app_context():
    db.create_all()
    
    # АДМИН СОЗДАЁТСЯ АВТОМАТИЧЕСКИ
    if not User.query.filter_by(email='admin@gmail.com').first():
        admin = User(
            username='admin',
            email='admin@gmail.com',
            password_hash=generate_password_hash('admin123'),
            role='admin'
        )
        db.session.add(admin)
        db.session.commit()
        print("АДМИН СОЗДАН! Логин: admin@gmail.com | Пароль: admin123")

# МАРШРУТЫ
@app.route('/')
def index():
    requests = Request.query.filter_by(status='active').order_by(Request.date_created.desc()).all()
    return render_template('index.html', requests=requests)

@app.route('/register', methods=['GET','POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        if User.query.filter_by(email=request.form['email']).first():
            flash('Email уже занят', 'danger')
        else:
            user = User(
                username=request.form['username'],
                email=request.form['email'],
                password_hash=generate_password_hash(request.form['password']),
                role=request.form.get('role', 'receiver')
            )
            db.session.add(user)
            db.session.commit()
            flash('Регистрация прошла!', 'success')
            return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        user = User.query.filter_by(email=request.form['email']).first()
        if user and check_password_hash(user.password_hash, request.form['password']):
            login_user(user)
            return redirect(url_for('index'))
        flash('Неправильно!', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/create_request', methods=['GET','POST'])
@login_required
def create_request():
    if current_user.role != 'receiver':
        flash('Только нуждающиеся!', 'warning')
        return redirect(url_for('index'))
    if request.method == 'POST':
        req = Request(
            title=request.form['title'],
            description=request.form['description'],
            target_amount=int(request.form['target_amount']),
            user_id=current_user.id
        )
        db.session.add(req)
        db.session.commit()
        flash('Сбор создан!', 'success')
        return redirect(url_for('index'))
    return render_template('create_request.html')

@app.route('/help/<int:request_id>', methods=['GET','POST'])
@login_required
def help_request(request_id):
    req = Request.query.get_or_404(request_id)
    if current_user.role != 'donor':
        flash('Только доноры!', 'danger')
        return redirect(url_for('index'))
    if request.method == 'POST':
        amount = int(request.form['amount'])
        if amount > 0:
            req.collected += amount
            if req.collected >= req.target_amount:
                req.status = 'completed'
            db.session.commit()
            flash(f'Спасибо за {amount} ₽!', 'success')
        return redirect(url_for('index'))
    return render_template('help.html', req=req)

# EXCEL — ТОЛЬКО ДЛЯ ЗАЛОГИНЕННЫХ
@app.route('/export/excel')
@login_required
def export_excel():
    data = [{'Заголовок': r.title, 'Нужно': r.target_amount, 'Собрано': r.collected, 'Автор': r.author.username} 
            for r in Request.query.all()]
    df = pd.DataFrame(data)
    output = io.BytesIO()
    df.to_excel(output, index=False)
    output.seek(0)
    return send_file(output, as_attachment=True, download_name="сборы.xlsx")

# PDF — ТОЛЬКО ДЛЯ ЗАЛОГИНЕННЫХ
@app.route('/export/pdf')
@login_required
def export_pdf():
    pdf = FPDF()
    pdf.add_page()
    
    # ШРИФТЫ — РАБОТАЮТ!
    pdf.add_font('DejaVu', '', str(BASE_DIR / 'DejaVuSans.ttf'), uni=True)
    pdf.add_font('DejaVu', 'B', str(BASE_DIR / 'DejaVuSans-Bold.ttf'), uni=True)
    
    pdf.set_font('DejaVu', 'B', 16)
    pdf.cell(0, 10, 'Взаимопомощь — Все сборы', ln=True, align='C')
    pdf.ln(10)
    pdf.set_font('DejaVu', '', 12)

    for r in Request.query.all():
        status = "Завершён" if r.status == 'completed' else "Активен"
        text = f"{r.title} | Нужно: {r.target_amount} ₽ | Собрано: {r.collected} ₽ | Автор: {r.author.username}"
        pdf.multi_cell(0, 10, text)
        pdf.ln(5)

    output = io.BytesIO()
    pdf.output(output)
    output.seek(0)
    return send_file(output, as_attachment=True, download_name="сборы.pdf", mimetype='application/pdf')

if __name__ == '__main__':
    app.run(debug=True)