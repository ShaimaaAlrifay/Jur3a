#!/usr/bin/env python3
"""Email the latest issue of «جرعة».

Two ways to send (pick one):
  0) Buttondown (all site subscribers) -> set BUTTONDOWN_API_KEY  [preferred: no manual list]
  A) Gmail (from your own address)  -> set SMTP_USER + SMTP_PASSWORD (a Gmail App Password)
  B) Resend (from your domain)      -> set RESEND_API_KEY + EMAIL_FROM

Always set:
  EMAIL_TO  comma-separated recipients (sent as BCC, so they don't see each other)
  SITE_URL  public site URL without trailing slash (default: site_url in site.json)

The email is the full issue, rendered by scripts/email_render.py from the same src/NNN.html as the site.
  ISSUE=NNN       email this issue instead of the latest
  DRY_RUN=1       write email-preview/NNN.html + .txt and send nothing
  TEST_TO=addr    send one copy, subject «[تجربة] …», to this address only via Gmail (never Buttondown/subscribers)
"""
import datetime, json, os, smtplib, sys, urllib.request, urllib.error
from email.message import EmailMessage
from email.utils import formataddr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from email_render import pick, render_issue, site_url, write_preview  # noqa: E402


def build():
    issue = pick(os.environ.get("ISSUE", "").strip())
    return issue, *render_issue(issue, site_url())


def recipients():
    return [e.strip() for e in os.environ["EMAIL_TO"].split(",") if e.strip()]


def send_gmail(subject, html, text, to=None):
    user = os.environ["SMTP_USER"]
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = formataddr(("جرعة", user))
    msg["To"] = to or user
    if not to:
        msg["Bcc"] = ", ".join(recipients())
    msg.set_content(text)
    msg.add_alternative(html, subtype="html")
    with smtplib.SMTP_SSL(os.environ.get("SMTP_HOST", "smtp.gmail.com"), int(os.environ.get("SMTP_PORT", "465"))) as s:
        s.login(user, os.environ["SMTP_PASSWORD"])
        s.send_message(msg)
    print("sent via SMTP to", to or f"{len(recipients())} recipient(s)")


def send_resend(subject, html, text):
    body = json.dumps({"from": os.environ["EMAIL_FROM"], "to": [os.environ.get("EMAIL_FROM_ADDR", recipients()[0])],
                       "bcc": recipients(), "subject": subject, "html": html, "text": text}).encode()
    req = urllib.request.Request("https://api.resend.com/emails", data=body, method="POST", headers={
        "Authorization": f"Bearer {os.environ['RESEND_API_KEY']}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        print("sent via Resend:", r.status)


def send_buttondown(subject, html, text):
    """Send to every confirmed Buttondown subscriber (they sign up on the site)."""
    import json
    riyadh_date = (datetime.datetime.utcnow() + datetime.timedelta(hours=3)).date()
    send_at = datetime.datetime.combine(riyadh_date, datetime.time(5, 0))  # 08:00 Riyadh, in UTC
    if datetime.datetime.utcnow() < send_at - datetime.timedelta(minutes=5):
        fields = {"status": "scheduled", "publish_date": send_at.strftime("%Y-%m-%dT%H:%M:%SZ")}
        print("scheduling Buttondown email for", fields["publish_date"])
    else:
        fields = {"status": "about_to_send"}
    payload = json.dumps({"subject": subject, "body": html, **fields}).encode()
    def post(confirm):
        h = {"Authorization": f"Token {os.environ['BUTTONDOWN_API_KEY']}", "Content-Type": "application/json"}
        if confirm:
            h["X-Buttondown-Live-Dangerously"] = "true"  # one-time per API key
        req = urllib.request.Request("https://api.buttondown.com/v1/emails", data=payload, method="POST", headers=h)
        with urllib.request.urlopen(req) as r:
            print("sent via Buttondown:", r.status)
    try:
        q = urllib.request.Request("https://api.buttondown.com/v1/emails?ordering=-creation_date",
                                   headers={"Authorization": f"Token {os.environ['BUTTONDOWN_API_KEY']}"})
        with urllib.request.urlopen(q) as r:
            existing = json.load(r).get("results", [])
        if any(e.get("subject") == subject for e in existing[:50]):
            print("Buttondown already has an email with this subject; not sending again.")
            return
    except urllib.error.URLError as e:
        print("could not check for duplicates:", e)
    try:
        post(False)
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")
        if e.code == 400 and "sending_requires_confirmation" in detail:
            post(True)
        else:
            sys.exit(f"Buttondown error {e.code}: {detail}")


def main():
    issue, subject, html, text = build()
    if os.environ.get("DRY_RUN") in ("1", "true"):
        for f in write_preview(issue, subject, html, text):
            print("wrote", os.path.relpath(f, ROOT))
        print(f"subject: {subject} · {len(html.encode()) // 1024} KB")
        print("DRY RUN, nothing sent")
        return
    test_to = os.environ.get("TEST_TO", "").strip()
    if test_to:
        if not (os.environ.get("SMTP_USER") and os.environ.get("SMTP_PASSWORD")):
            sys.exit("TEST_TO needs SMTP_USER and SMTP_PASSWORD (Gmail); the test never goes through Buttondown.")
        send_gmail("[تجربة] " + subject, html, text, to=test_to)
        return
    # Only email an issue on the day it is published, so edits to older issues never resend anything.
    riyadh_today = (datetime.datetime.utcnow() + datetime.timedelta(hours=3)).date().isoformat()
    if issue["date"] != riyadh_today and not os.environ.get("FORCE_SEND"):
        print(f"Issue #{issue['number']} is dated {issue['date']}, not today ({riyadh_today}); not emailing.")
        return
    if os.environ.get("BUTTONDOWN_API_KEY"):
        try:
            send_buttondown(subject, html, text)
            return
        except (SystemExit, Exception) as e:
            print("Buttondown failed:", e)
            if not os.environ.get("SMTP_USER"):
                raise
            # never leave the owner without the issue: fall back to Gmail, then mark the run as failed
            if not os.environ.get("EMAIL_TO", "").strip():
                os.environ["EMAIL_TO"] = os.environ["SMTP_USER"]
            send_gmail(subject, html, text)
            sys.exit("Buttondown failed; sent via Gmail fallback instead.")
    if os.environ.get("SMTP_USER"):
        send_gmail(subject, html, text)
    elif os.environ.get("RESEND_API_KEY"):
        send_resend(subject, html, text)
    else:
        sys.exit("Set SMTP_USER/SMTP_PASSWORD (Gmail) or RESEND_API_KEY/EMAIL_FROM.")


if __name__ == "__main__":
    main()
