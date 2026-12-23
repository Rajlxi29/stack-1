from zoneinfo import ZoneInfo
from datetime import datetime, timedelta
import requests
import icalendar
import recurring_ical_events
from dotenv import load_dotenv
import os
import re

load_dotenv()

TZ = ZoneInfo("Asia/Kolkata")
WORK_START, WORK_END = 10, 8

ical_access = os.environ["Icallaccesskey"]

DEADLINE_WORDS = re.compile(r"\b(due|exam|deadline|assignment|last date|submit|submission|)\b")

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

def _events(days):
    url = ical_access
    if not url:
        print("DEBUG: ICAL_URL missing")
        return []
        
    cal = icalendar.Calendar.from_ical(requests.get(url, timeout=15).content)
    now = datetime.now(TZ)
    out = []
    for ev in recurring_ical_events.of(cal).between(now, now + timedelta(days=days)):
        s = ev["DTSTART"].dt
        title = str(ev.get("SUMMARY", "no title"))
        if isinstance(s, datetime):                            # all-day
            if "DTEND" in ev:
                e = ev["DTEND"].dt
            elif "DURATION" in ev:
                e = s + ev["DURATION"].dt
            else:
                e = s + timedelta(hours=1)
            if s.tzinfo is None: s = s.replace(tzinfo=TZ)
            if e.tzinfo is None: e = e.replace(tzinfo=TZ)
            # s, e = s.astimezone(TZ), e.astimezone(TZ)
            # print("DEBUG busy:", ev.get("SUMMARY"), s, "->", e)
            out.append({"title": title, "start": s.astimezone(TZ), "end": e.astimezone(TZ), "all_day": False})
        else:
            out.append({"title": title, "start": s, "end": None, "all_day": True })
    return sorted(out, key=lambda x: (x["start"] if not x["all_day"] else datetime.combine(x["start"], datetime.time.min(), TZ)))

WORK_START, WORK_END = 10, 18          # 24-hour clock, START must be < END


def get_deadline(days=30):
    """All day events or the events with deadline"""
    return [e for e in _events(days) if e["all_day"] or DEADLINE_WORDS.search(e["title"])]

def get_busy_slots(days=7):
    """Timed events only: what blocks your schedule"""
    return [e for e in _events(days) if not e["all_day"]]

def _fmt(e):
    if e["all_day"]:
        return f'{e["start"].strftime("%a %d %b")} (all day): {e["title"]}'
    return f'{e["start"].strftime("%a %d %b, %I:%M %p")} - {e["end"].strftime("%I:%M %p")}: {e["title"]}'

def get_free_slotss(days=5, minutes=60, max_slots=3, buffer_min=15, deadline_buffer_days=1):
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

def get_free_slots(days=5, minutes=60, max_slots=3, buffer_min=15, deadline_buffer_days=1):
    events = _events(days + 2)                         # fetch once
    busy = [(e["start"], e["end"]) for e in events if not e["all_day"]]

    # Dates to protect: deadline day and the day(s) before it
    heavy = set()
    for e in events:
        if e["all_day"] or DEADLINE_WORDS.search(e["title"]):
            d = e["start"].date() if not e["all_day"] else e["start"]
            for k in range(deadline_buffer_days + 1):
                heavy.add(d - timedelta(days=k))

    gap = timedelta(minutes=buffer_min)
    today = datetime.now(TZ).replace(hour=0, minute=0, second=0, microsecond=0)
    preferred, fallback = [], []

    for d in range(1, days + 1):
        day = today + timedelta(days=d)
        if day.weekday() >= 5:
            continue                                   # skip weekends
        t = day.replace(hour=WORK_START)
        close = day.replace(hour=WORK_END)
        while t + timedelta(minutes=minutes) <= close:
            end = t + timedelta(minutes=minutes)
            if not any(s - gap < end and t < e + gap for s, e in busy):
                label = t.strftime("%a %d %b, %I:%M %p IST")
                (fallback if day.date() in heavy else preferred).append(label)
            t += timedelta(minutes=60)

    picked, seen_days = [], set()
    for s in preferred + fallback:
        day_key = s.split(",")[0]
        if day_key not in seen_days:
            picked.append(s); seen_days.add(day_key)
    picked += [s for s in preferred + fallback if s not in picked]

    return picked[:max_slots]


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

if __name__ == "__main__":
    print("Deadlines for next 30 days")
    for e in get_deadline(): print("", _fmt(e))
    print("Busy slots for next 7 days")
    for e in get_busy_slots(): print("", _fmt(e))