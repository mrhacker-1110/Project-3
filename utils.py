from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags


def send_donation_notification(donation):
    """Отправка уведомления о пожертвовании"""
    subject = f'Новое пожертвование для "{donation.help_request.title}"'
    
    html_message = render_to_string('emails/donation_notification.html', {
        'donation': donation,
        'help_request': donation.help_request,
    })
    
    plain_message = strip_tags(html_message)
    from_email = settings.DEFAULT_FROM_EMAIL
    to_email = donation.help_request.user.email
    
    try:
        send_mail(subject, plain_message, from_email, [to_email], html_message=html_message)
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False


def send_request_created_notification(help_request):
    """Уведомление о создании заявки"""
    subject = 'Ваша заявка на помощь создана'
    
    html_message = render_to_string('emails/request_created.html', {
        'help_request': help_request,
    })
    
    plain_message = strip_tags(html_message)
    from_email = settings.DEFAULT_FROM_EMAIL
    to_email = help_request.user.email
    
    try:
        send_mail(subject, plain_message, from_email, [to_email], html_message=html_message)
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False


def format_currency(amount):
    """Форматирование суммы в валюту"""
    return f"${amount:,.2f}"


def calculate_progress(amount_collected, amount_needed):
    """Расчет прогресса сбора средств"""
    if amount_needed > 0:
        percentage = (amount_collected / amount_needed) * 100
        return min(percentage, 100)  # Максимум 100%
    return 0


def validate_file_size(file, max_size_mb=10):
    """Проверка размера файла"""
    if file.size > max_size_mb * 1024 * 1024:
        return False, f"Файл слишком большой. Максимальный размер: {max_size_mb}MB"
    return True, ""


def validate_file_extension(file, allowed_extensions):
    """Проверка расширения файла"""
    ext = file.name.split('.')[-1].lower()
    if ext not in allowed_extensions:
        return False, f"Недопустимое расширение файла. Разрешены: {', '.join(allowed_extensions)}"
    return True, ""


class TranslationHelper:
    """Помощник для переводов"""
    
    translations = {
        'en': {
            'home': 'Home',
            'create_request': 'Create Request',
            'all_requests': 'All Requests',
            'dashboard': 'Dashboard',
            'logout': 'Logout',
            'login': 'Login',
            'register': 'Register',
            'about': 'About Us',
            'contact': 'Contact',
            'help_someone': 'Help Someone',
            'need_help': 'Need Help',
            'donate_now': 'Donate Now',
            'view_details': 'View Details',
            'collected': 'Collected',
            'goal': 'Goal',
            'donors': 'Donors',
        },
        'ru': {
            'home': 'Главная',
            'create_request': 'Создать заявку',
            'all_requests': 'Все заявки',
            'dashboard': 'Личный кабинет',
            'logout': 'Выйти',
            'login': 'Войти',
            'register': 'Регистрация',
            'about': 'О нас',
            'contact': 'Контакты',
            'help_someone': 'Помочь кому-то',
            'need_help': 'Нужна помощь',
            'donate_now': 'Пожертвовать',
            'view_details': 'Подробнее',
            'collected': 'Собрано',
            'goal': 'Цель',
            'donors': 'Благотворителей',
        }
    }
    
    @classmethod
    def get_translation(cls, key, language='ru'):
        """Получить перевод"""
        return cls.translations.get(language, {}).get(key, key)
    
    @classmethod
    def get_all_translations(cls, language='ru'):
        """Получить все переводы для языка"""
        return cls.translations.get(language, {})