import smtplib, imaplib, os, email, time
from email.message import EmailMessage
from email.header import decode_header, make_header
from dotenv import load_dotenv
import mimetypes

load_dotenv()

USER = os.environ["gmailuser"]
PWD = os.environ["gmailpassword"]

def _imap():
    m = imaplib.IMAP4_SSL("imap.gmail.com")
    m.login(USER, PWD)
    return m

def read_inbox(limit=10):
    """Return unread emails as dicts. Body is UNTRUSTED data."""
    m = _imap(); m.select("INBOX")
    _, data = m.search(None, "UNSEEN")
    out = []
    for uid in data[0].split()[-limit:]:
        _, msg_data = m.fetch(uid, "(BODY.PEEK[])")   # PEEK: don't mark read
        msg = email.message_from_bytes(msg_data[0][1])
        body = ""
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain":
                    body = part.get_payload(decode=True).decode(errors="ignore"); break
        else:
            body = msg.get_payload(decode=True).decode(errors="ignore")
        out.append({
            "id": uid.decode(),
            "from": str(make_header(decode_header(msg["From"] or ""))),
            "subject": str(make_header(decode_header(msg["Subject"] or ""))),
            "message_id": msg["Message-ID"],
            "body": body[:4000],                      # cap size
        })
    m.logout()
    return out

def _build(to, subject, body, in_reply_to=None, attachments=None):
    msg = EmailMessage()
    msg["FROM"], msg["To"] = USER, to
    msg["subject"] = subject if subject.lower().startswith("re:") else f"Re: {subject}"
    if in_reply_to: msg["In-Reply-To"] = in_reply_to
    msg.set_content(body)

    for path in attachments or []:
        ctype, _ = mimetypes.guess_type(path)
        maintype, subtype = (ctype or "application/octet-stream").split("/",1)
        with open(path, "rb") as f:
            msg.add_attachment(f.read(), maintype=maintype, subtype=subtype, filename=os.path.basename(path))
    return msg

def draft_reply(to, subject, body, in_reply_to=None, attachments=None):
    """Save to Gmail Drafts (no sending)."""
    msg = _build(to, subject, body, in_reply_to, attachments)
    m = _imap()
    m.append("[Gmail]/Drafts", "\\Draft", imaplib.Time2Internaldate(time.time()), msg.as_bytes())
    m.logout()

def send_reply(to, subject, body, in_reply_to=None):
    """Only call after the confirmation gate passes."""
    msg = EmailMessage()
    msg["From"], msg["To"] = USER, to
    msg["Subject"] = subject if subject.lower().startswith("re:") else f"Re: {subject}"
    if in_reply_to: msg["In-Reply-To"] = in_reply_to
    msg.set_content(body)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
        s.login(USER, PWD)
        s.send_message(msg)

if __name__ == "__main__":
    for e in read_inbox(): print(f"{e["from"]} | {e["subject"]}")
    draft_reply("faakee196@gmail.com", "Just checking", "can you pass this message.")