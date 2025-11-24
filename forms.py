# forms.py
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, TextAreaField, SubmitField, SelectField, IntegerField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange

class RegistrationForm(FlaskForm):
    username = StringField('Имя', validators=[DataRequired(), Length(2,100)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Пароль', validators=[DataRequired(), Length(min=6)])
    confirm = PasswordField('Подтвердите', validators=[DataRequired(), EqualTo('password')])
    role = SelectField('Кто вы?', choices=[('receiver', 'Мне нужна помощь'), ('donor', 'Я хочу помогать')])
    submit = SubmitField('Зарегистрироваться')

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Пароль', validators=[DataRequired()])
    submit = SubmitField('Войти')

class RequestForm(FlaskForm):
    title = StringField('Заголовок', validators=[DataRequired()])
    description = TextAreaField('Описание', validators=[DataRequired(), Length(min=20)])
    target_amount = IntegerField('Сколько нужно (руб)', validators=[DataRequired(), NumberRange(min=100)])
    submit = SubmitField('Создать сбор')