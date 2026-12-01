from zoneinfo import ZoneInfo
from datetime import datetime, timedelta
import requests
import icalendar
import recurring_ical_events
from dotenv import load_dotenv
import os

load_dotenv()

TZ = ZoneInfo("Asia/Kolkata")
WORK_START, WORK_END = 10, 8

ical_access = os.environ["Icallaccesskey"]

# def _busy(days):
#     url = ical_access
#     if not url: return []
#     cal = icalendar.Calendar.from_ical(requests.get(url, timeout=15).content)
#     now = datetime.now(TZ)
#     out = []
#     for ev in recurring_ical_events.of(cal).between(now, now + timedelta(days=days)):
#         s, e = ev["DTSTART"].dt, ev["DTEND"].dt
#         if not isinstance(s, datetime): continue          # skip all-day
#         out.append((s.astimezone(TZ), e.astimezone(TZ)))
#     return out

def _busy(days):
    url = ical_access
    if not url:
        print("DEBUG: ICAL_URL missing")
        return []
    cal = icalendar.Calendar.from_ical(requests.get(url, timeout=15).content)
    now = datetime.now(TZ)
    out = []
    for ev in recurring_ical_events.of(cal).between(now, now + timedelta(days=days)):
        s = ev["DTSTART"].dt
        if not isinstance(s, datetime):
            continue                                   # all-day
        if "DTEND" in ev:
            e = ev["DTEND"].dt
        elif "DURATION" in ev:
            e = s + ev["DURATION"].dt
        else:
            e = s + timedelta(hours=1)
        if s.tzinfo is None: s = s.replace(tzinfo=TZ)
        if e.tzinfo is None: e = e.replace(tzinfo=TZ)
        s, e = s.astimezone(TZ), e.astimezone(TZ)
        print("DEBUG busy:", ev.get("SUMMARY"), s, "->", e)
        out.append((s, e))
    return out

WORK_START, WORK_END = 10, 18          # 24-hour clock, START must be < END

def get_free_slots(days=3, minutes=60, max_slots=3):
    assert 0 <= WORK_START < WORK_END <= 24, "check WORK_START / WORK_END"
    busy, slots = _busy(days), []
    today = datetime.now(TZ).replace(hour=0, minute=0, second=0, microsecond=0)
    for d in range(1, days + 1):
        day = today + timedelta(days=d)
        if day.weekday() >= 5:
            continue                                   # skip weekends
        t = day.replace(hour=WORK_START)
        close = day.replace(hour=WORK_END)
        while t + timedelta(minutes=minutes) <= close:
            end = t + timedelta(minutes=minutes)
            if not any(s < end and t < e for s, e in busy):
                slots.append(t.strftime("%a %d %b, %I:%M %p IST"))
                if len(slots) >= max_slots:
                    return slots
            t += timedelta(minutes=60)
    return slots

# def get_free_slots(days=3, minutes=60, max_slots=3):
#     busy, slots = _busy(days), []
#     day = datetime.now(TZ).replace(minute=0, second=0, microsecond=0)

#     for d in range(1, days + 1):                          # start tomorrow
#         base = (day + timedelta(days=d)).replace(hour=WORK_START)
#         if base.weekday() >= 5: continue                  # skip weekends
#         t = base

#         while t + timedelta(minutes=minutes) <= base.replace(hour=WORK_END):
#             end = t + timedelta(minutes=minutes)
#             if not any(s < end and t < e for s, e in busy):
#                 slots.append(t.strftime("%a %d %b, %I:%M %p IST"))
#                 if len(slots) >= max_slots: return slots
#             t += timedelta(minutes=60)

#     return slots