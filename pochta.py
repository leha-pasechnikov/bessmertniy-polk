import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from config import EMAIL_ADDRESS, EMAIL_PASSWORD
import logging

logger = logging.getLogger('app')

def send_mail(reset_link, recipients):
    try:
        server = 'smtp.mail.ru'
        user = EMAIL_ADDRESS
        password = EMAIL_PASSWORD
        # print(reset_link, recipients)
        recipients = recipients
        sender = EMAIL_ADDRESS
        subject = 'Сброс пароля'

        # Read the HTML content from the file
        with open('reset_password_template.html', 'r', encoding='utf-8') as file:
            html = file.read()

        # Replace the placeholder with the reset link
        html = html % (reset_link)

        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = 'Vodnomstroyu support <' + sender + '>'
        msg['To'] = ', '.join(recipients)
        msg['Reply-To'] = sender
        msg['Return-Path'] = sender

        part_html = MIMEText(html, 'html')

        msg.attach(part_html)

        mail = smtplib.SMTP_SSL(server)
        mail.login(user, password)
        mail.sendmail(sender, recipients, msg.as_string())
        mail.quit()
        return True
    except Exception as err:
        # import traceback
        # print(traceback.format_exc())
        logger.error(f'ошибка отправки письма {str(err)}')
        return False


if __name__ == '__main__':
    recipients = ['-------------']
    send_mail(reset_link='http://127.0.0.1:5000/reset_password/WyJmb3JfcHJvZ2tpZHNAbWFpbC5ydSJd.Z4qMvQ.oWmcH_v9prZM2Vjv2pfqPj4GZVI', recipients=recipients)