import os
from flask import Flask, render_template, redirect, url_for, flash, request, send_file
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Request
from forms import RegistrationForm, LoginForm, RequestForm, UpdateStatusForm
from utils import export_requests_to_excel, export_requests_to_pdf

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
app.config['SECRET_KEY'] = 'supersecretkey_replace_me'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'database.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# create DB if not exist
with app.app_context():
    db.create_all()

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- Helpers ---
def create_admin_if_not_exists():
    admin = User.query.filter_by(role='admin').first()
    if not admin:
        a = User(username='admin', email='admin@carehelp.local', password_hash=generate_password_hash('admin123'), role='admin')
        db.session.add(a)
        db.session.commit()
# create default admin on first run
with app.app_context():
    create_admin_if_not_exists()

# --- Routes ---
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET','POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    form = RegistrationForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data).first():
            flash('Пользователь с таким email уже существует', 'danger')
            return redirect(url_for('register'))
        u = User(username=form.username.data, email=form.email.data, password_hash=generate_password_hash(form.password.data), role='user')
        db.session.add(u)
        db.session.commit()
        flash('Регистрация успешна. Войдите в систему', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', form=form)

@app.route('/login', methods=['GET','POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    form = LoginForm()
    if form.validate_on_submit():
        u = User.query.filter_by(email=form.email.data).first()
        if u and check_password_hash(u.password_hash, form.password.data):
            login_user(u)
            flash('Вход выполнен', 'success')
            return redirect(url_for('dashboard') if u.role != 'admin' else url_for('admin_dashboard'))
        flash('Неверный email или пароль', 'danger')
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Вы вышли', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    # volunteers/admin can also see others if you want; by default:
    if current_user.role == 'admin':
        return redirect(url_for('admin_dashboard'))
    if current_user.role == 'volunteer':
        # volunteer sees open requests to pick up
        requests_ = Request.query.filter(Request.status != 'done').order_by(Request.date_created.desc()).all()
    else:
        # normal user sees only own requests
        requests_ = Request.query.filter_by(user_id=current_user.id).order_by(Request.date_created.desc()).all()
    return render_template('dashboard.html', requests=requests_)

@app.route('/create_request', methods=['GET','POST'])
@login_required
def create_request():
    form = RequestForm()
    if form.validate_on_submit():
        r = Request(title=form.title.data, description=form.description.data, user_id=current_user.id)
        db.session.add(r)
        db.session.commit()
        flash('Заявка создана', 'success')
        return redirect(url_for('dashboard'))
    return render_template('create_request.html', form=form)

@app.route('/request/<int:request_id>', methods=['GET','POST'])
@login_required
def request_detail(request_id):
    req = Request.query.get_or_404(request_id)
    # permission: owner or admin or volunteer (if you want)
    if current_user.role == 'user' and req.user_id != current_user.id:
        flash('Нет доступа', 'danger')
        return redirect(url_for('dashboard'))
    form = UpdateStatusForm()
    if form.validate_on_submit():
        # only admin or volunteer can change status
        if current_user.role in ('admin','volunteer'):
            req.status = form.status.data
            db.session.commit()
            flash('Статус обновлён', 'success')
            return redirect(url_for('request_detail', request_id=request_id))
        else:
            flash('У вас нет прав менять статус', 'danger')
    return render_template('request_detail.html', req=req, form=form)

@app.route('/admin')
@login_required
def admin_dashboard():
    if current_user.role != 'admin':
        flash('Только для админа', 'danger')
        return redirect(url_for('dashboard'))
    requests_ = Request.query.order_by(Request.date_created.desc()).all()
    users = User.query.all()
    return render_template('admin_dashboard.html', requests=requests_, users=users)

# Export endpoints
@app.route('/export/excel')
@login_required
def export_excel():
    # admin export all, volunteer maybe filtered, user export own
    if current_user.role == 'admin':
        requests_ = Request.query.all()
    elif current_user.role == 'volunteer':
        requests_ = Request.query.filter(Request.status != 'done').all()
    else:
        requests_ = Request.query.filter_by(user_id=current_user.id).all()
    path = export_requests_to_excel(requests_)
    return send_file(path, as_attachment=True)

@app.route('/export/pdf')
@login_required
def export_pdf():
    if current_user.role == 'admin':
        requests_ = Request.query.all()
    elif current_user.role == 'volunteer':
        requests_ = Request.query.filter(Request.status != 'done').all()
    else:
        requests_ = Request.query.filter_by(user_id=current_user.id).all()
    path = export_requests_to_pdf(requests_)
    return send_file(path, as_attachment=True)

# Admin approve/reject quick actions
@app.route('/admin/approve/<int:request_id>')
@login_required
def admin_approve(request_id):
    if current_user.role != 'admin':
        flash('Нет прав', 'danger'); return redirect(url_for('dashboard'))
    r = Request.query.get_or_404(request_id)
    r.status = 'in_progress'
    db.session.commit()
    flash('Заявка отмечена как в процессе', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/done/<int:request_id>')
@login_required
def admin_done(request_id):
    if current_user.role != 'admin':
        flash('Нет прав', 'danger'); return redirect(url_for('dashboard'))
    r = Request.query.get_or_404(request_id)
    r.status = 'done'
    db.session.commit()
    flash('Заявка помечена как выполнена', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/reject/<int:request_id>')
@login_required
def admin_reject(request_id):
    if current_user.role != 'admin':
        flash('Нет прав', 'danger'); return redirect(url_for('dashboard'))
    r = Request.query.get_or_404(request_id)
    r.status = 'rejected'
    db.session.commit()
    flash('Заявка отклонена', 'info')
    return redirect(url_for('admin_dashboard'))

if __name__ == '__main__':
    app.run(debug=True)
