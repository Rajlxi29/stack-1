import smtplib, os
from email.message import EmailMessage
from dotenv import load_dotenv

load_dotenv()

USER, PWD = os.getenv("gmailuser"), os.getenv("gmailpassword")

TESTS = [
    ("Meet", "tell me the time when you are ready to meet")
]

with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
    s.login(USER, PWD)
    for subj, body in TESTS:
        m = EmailMessage()
        m["FROM"], m["To"], m["Subject"] = USER, USER, subj
        m.set_content(body)
        s.send_message(m)

print("sent", len(TESTS))