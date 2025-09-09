import requests
from bs4 import BeautifulSoup
import time


class FormHandler:
    def __init__(self, form_url):
        self.form_url = form_url
        self.session = requests.Session()

    def get_form_fields(self):
        """Получает поля формы"""
        try:
            response = self.session.get(self.form_url)
            soup = BeautifulSoup(response.text, 'html.parser')

            form = soup.find('form')
            if not form:
                return None

            fields = {}
            for input_tag in form.find_all(['input', 'textarea', 'select']):
                name = input_tag.get('name')
                if name:
                    fields[name] = {
                        'type': input_tag.name,
                        'required': input_tag.get('required') is not None
                    }

            return fields

        except Exception as e:
            print(f"Error getting form fields: {e}")
            return None

    def submit_form(self, form_data):
        """Отправляет заполненную форму"""
        try:
            # Сначала получаем CSRF токен если есть
            response = self.session.get(self.form_url)
            soup = BeautifulSoup(response.text, 'html.parser')

            form = soup.find('form')
            if not form:
                return False, "Form not found"

            # Добавляем скрытые поля
            final_data = {}
            for input_tag in form.find_all('input', type='hidden'):
                name = input_tag.get('name')
                value = input_tag.get('value', '')
                if name:
                    final_data[name] = value

            # Добавляем пользовательские данные
            final_data.update(form_data)

            # Определяем метод отправки
            method = form.get('method', 'get').lower()
            action = form.get('action', self.form_url)

            if method == 'post':
                response = self.session.post(action, data=final_data)
            else:
                response = self.session.get(action, params=final_data)

            return True, "Form submitted successfully"

        except Exception as e:
            return False, f"Error submitting form: {e}"