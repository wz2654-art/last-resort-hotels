"""Last Resort Hotels staff portal prototype (Python standard library only)."""
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import os
import sqlite3

ROOT = Path(__file__).resolve().parent
DB = ROOT / 'LastResortHotels.db'


def query(sql, params=()):
    with sqlite3.connect(DB) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA foreign_keys = ON')
        return conn.execute(sql, params).fetchall()


def e(value):
    return escape('' if value is None else str(value))


CSS = """
:root{font-family:Arial,sans-serif;color:#203729;background:#f6f5ef}
*{box-sizing:border-box}body{margin:0}header{background:#21432f;color:white;padding:22px 5vw}
header h1{margin:0;font-family:Georgia,serif;font-size:30px}header p{margin:4px 0 0;color:#d8e6d6}
nav{display:flex;gap:22px;margin-top:18px}nav a{color:#fff;text-decoration:none;font-weight:bold}
main{max-width:1120px;margin:36px auto;padding:0 22px}h2{font-family:Georgia,serif;font-size:36px;margin:0 0 16px}
h3{margin:0 0 16px}.muted{color:#637267}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:16px}
.card{background:white;border:1px solid #d8dfd5;border-radius:12px;padding:22px;margin:18px 0;box-shadow:0 2px 6px #0000000b}
.metric{font-size:38px;font-weight:700;color:#21432f}.pill{display:inline-block;background:#e5efdf;color:#21432f;padding:6px 11px;border-radius:20px;font-weight:bold}
table{width:100%;border-collapse:collapse;background:white}td,th{text-align:left;padding:13px;border-bottom:1px solid #d8dfd5}th{background:#e9eee8}
input{padding:12px;border:1px solid #aab9aa;border-radius:8px;font-size:17px;width:230px}button,.button{display:inline-block;background:#21432f;color:white;border:0;border-radius:8px;padding:13px 18px;text-decoration:none;font-size:16px;cursor:pointer}
.button.secondary{background:#e5efdf;color:#21432f}.row{display:flex;gap:12px;align-items:center;flex-wrap:wrap}.note{background:#fff4d9;border-left:4px solid #be8e33;padding:12px 16px}
footer{max-width:1120px;margin:36px auto;padding:0 22px;color:#637267;font-size:13px}a{color:#205c3b}
"""


def page(title, body):
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} | Last Resort Hotels</title><style>{CSS}</style></head><body><header><h1>Last Resort Hotels</h1><p>Staff operations prototype · synthetic 2026 data</p><nav><a href="/">Overview</a><a href="/reservations">Reservations</a><a href="/rooms">Rooms</a></nav></header><main>{body}</main><footer>Demo application backed by the project SQLite database. Dates and people are fictional.</footer></body></html>'''


def overview():
    tables=[('Properties','hotel_complex'),('Rooms','room'),('Reservations','reservation'),('Events','event')]
    cards=''.join(f'<div class="card"><div class="metric">{query("SELECT COUNT(*) AS n FROM "+t)[0]["n"]:,}</div><div>{label}</div></div>' for label,t in tables)
    return page('Overview',f'''<h2>Operations overview</h2><p class="muted">Explore the populated hotel database and match a reservation to rooms.</p><div class="grid">{cards}</div><div class="card"><h3>Live demo path</h3><p>Open reservation <strong>1136</strong>, inspect its requirements, then run room matching across the property hierarchy, capacity, availability, and readiness records.</p><a class="button" href="/reservation/1136">Open reservation 1136</a></div><div class="note">The seeded activity covers January–June 2026, with forward reservations in July. This is a retrospective classroom demo.</div>''')


def reservations(search=''):
    search=search.strip()[:80]
    if search.isdigit():
        rows=query('''SELECT r.reservationId,r.startAt,r.endAt,r.reservationStatus,
            COALESCE(p.firstName||' '||p.lastName,o.organizationName,'Party '||r.bookingPartyId) AS guest
            FROM reservation r LEFT JOIN person p ON p.partyId=r.bookingPartyId
            LEFT JOIN organization o ON o.partyId=r.bookingPartyId
            WHERE r.reservationId=? ORDER BY r.reservationId DESC LIMIT 30''',(int(search),))
    else:
        rows=query('''SELECT r.reservationId,r.startAt,r.endAt,r.reservationStatus,
            COALESCE(p.firstName||' '||p.lastName,o.organizationName,'Party '||r.bookingPartyId) AS guest
            FROM reservation r LEFT JOIN person p ON p.partyId=r.bookingPartyId
            LEFT JOIN organization o ON o.partyId=r.bookingPartyId
            ORDER BY r.reservationId DESC LIMIT 30''')
    trs=''.join(f'<tr><td><a href="/reservation/{r["reservationId"]}">#{r["reservationId"]}</a></td><td>{e(r["guest"])}</td><td>{e(r["startAt"])}</td><td>{e(r["endAt"])}</td><td>{e(r["reservationStatus"])}</td></tr>' for r in rows)
    return page('Reservations',f'''<h2>Reservations</h2><form class="row" method="get"><label for="q">Reservation ID</label><input id="q" name="q" inputmode="numeric" value="{e(search)}" placeholder="Try 1136"><button>Search</button></form><div class="card"><table><thead><tr><th>ID</th><th>Booking party</th><th>Start</th><th>End</th><th>Status</th></tr></thead><tbody>{trs or '<tr><td colspan="5">No matching reservation</td></tr>'}</tbody></table></div>''')


def reservation(rid):
    rows=query('''SELECT r.*,COALESCE(p.firstName||' '||p.lastName,o.organizationName,'Party '||r.bookingPartyId) AS guest
        FROM reservation r LEFT JOIN person p ON p.partyId=r.bookingPartyId
        LEFT JOIN organization o ON o.partyId=r.bookingPartyId WHERE r.reservationId=?''',(rid,))
    if not rows:return page('Not found','<h2>Reservation not found</h2>')
    r=rows[0]
    reqs=query('SELECT * FROM reservation_requirement WHERE reservationId=?',(rid,))
    assignments=query('''SELECT a.*, rm.roomNumber FROM room_assignment a JOIN room rm ON rm.roomId=a.roomId
       JOIN reservation_requirement q ON q.requirementId=a.requirementId WHERE q.reservationId=? AND a.assignmentStatus<>'cancelled' ''',(rid,))
    req_html=''.join(f'<div class="card"><h3>{e(q["requirementType"]).title()} room request</h3><p>{e(q["guestCount"])} guests · minimum sleeping capacity {e(q["minimumSleepingCapacity"])} · {e(q["smokingPreference"])} · accessible required: {"yes" if q["accessibleRequired"] else "no"}</p><a class="button" href="/match/{rid}">Find eligible rooms</a></div>' for q in reqs)
    assigned=', '.join(e(a['roomNumber']) for a in assignments) or 'No room assigned'
    return page(f'Reservation {rid}',f'''<h2>Reservation #{rid}</h2><p class="pill">{e(r['reservationStatus']).title()}</p><div class="grid"><div class="card"><h3>Booking party</h3><p>{e(r['guest'])}</p></div><div class="card"><h3>Stay</h3><p>{e(r['startAt'])}<br>to {e(r['endAt'])}</p></div><div class="card"><h3>Assignment</h3><p>{assigned}</p></div></div><p class="muted">Preference: {e(r['preferenceNotes']) or 'None'}</p>{req_html}''')


MATCH_SQL='''SELECT rm.roomId,h.complexName,b.buildingName,w.wingCode,f.floorNumber,
    rm.roomNumber,rm.roomCategory,rm.sleepingCapacity,rm.baseDailyRate
    FROM reservation_requirement q JOIN reservation rv ON rv.reservationId=q.reservationId
    CROSS JOIN room rm JOIN floor f ON f.floorId=rm.floorId JOIN wing w ON w.wingId=f.wingId
    JOIN building b ON b.buildingId=w.buildingId JOIN hotel_complex h ON h.complexId=b.complexId
    WHERE q.reservationId=? AND q.requirementType='sleeping' AND rm.sleepingCapacity>0
    AND rm.sleepingCapacity>=MAX(COALESCE(q.minimumSleepingCapacity,0),COALESCE(q.guestCount,0))
    AND (q.accessibleRequired=0 OR w.accessible=1)
    AND (q.smokingPreference IS NULL OR q.smokingPreference='any' OR rm.canSmoke=(q.smokingPreference='smoking'))
    AND (rv.preferenceNotes IS NULL OR rv.preferenceNotes NOT LIKE '%Harbor House%' OR h.complexName='Harbor House')
    AND NOT EXISTS(SELECT 1 FROM requirement_bed need WHERE need.requirementId=q.requirementId
      AND NOT EXISTS(SELECT 1 FROM room_bed rb WHERE rb.roomId=rm.roomId AND rb.bedTypeId=need.bedTypeId AND rb.quantity>=need.minimumQuantity))
    AND NOT EXISTS(SELECT 1 FROM room_assignment a WHERE a.roomId=rm.roomId AND a.assignmentStatus<>'cancelled'
      AND a.scheduledStartAt<rv.endAt AND a.scheduledEndAt>rv.startAt)
    AND NOT EXISTS(SELECT 1 FROM event_room er JOIN time_slot ts ON ts.timeSlotId=er.timeSlotId
      WHERE er.roomId=rm.roomId AND datetime(er.usageDate||' '||ts.startTime)<rv.endAt
      AND datetime(er.usageDate||' '||ts.endTime)>rv.startAt)
    AND (SELECT s.roomStatus FROM room_status_history s WHERE s.roomId=rm.roomId
      AND s.effectiveAt<=rv.startAt ORDER BY s.effectiveAt DESC LIMIT 1)='ready'
    AND NOT EXISTS(SELECT 1 FROM room_status_history s WHERE s.roomId=rm.roomId
      AND s.effectiveAt>rv.startAt AND s.effectiveAt<rv.endAt AND s.roomStatus<>'ready')
    ORDER BY h.complexName,w.wingSequence,CAST(rm.roomNumber AS INTEGER) LIMIT 20'''


def match(rid):
    if not query('SELECT 1 FROM reservation WHERE reservationId=?',(rid,)):
        return page('Not found','<h2>Reservation not found</h2>')
    rooms=query(MATCH_SQL,(rid,))
    trs=''.join(f'<tr><td><a href="/room/{r["roomId"]}">{e(r["complexName"])} / {e(r["buildingName"])} / {e(r["wingCode"])} / {e(r["roomNumber"])}</a></td><td>{e(r["roomCategory"])}</td><td>{e(r["sleepingCapacity"])}</td><td>${float(r["baseDailyRate"]):,.2f}</td></tr>' for r in rooms)
    return page('Room matches',f'''<h2>Eligible rooms for #{rid}</h2><p class="muted">Live SQL checks capacity, smoking and access needs, bed requirements, overlapping assignments and events, and recorded readiness at the stay start.</p><div class="card"><p><strong>{len(rooms)} displayed candidates</strong> (limit 20)</p><table><thead><tr><th>Location</th><th>Category</th><th>Sleeps</th><th>Base rate / day</th></tr></thead><tbody>{trs or '<tr><td colspan="4">No eligible rooms found</td></tr>'}</tbody></table></div><a class="button secondary" href="/reservation/{rid}">Back to reservation</a><p class="note">Results are a recommendation, not a confirmed assignment. Recheck status and availability before booking.</p>''')


def rooms():
    rows=query('''SELECT rm.roomId,h.complexName,b.buildingName,w.wingCode,rm.roomNumber,rm.roomCategory,rm.sleepingCapacity
       FROM room rm JOIN floor f ON f.floorId=rm.floorId JOIN wing w ON w.wingId=f.wingId
       JOIN building b ON b.buildingId=w.buildingId JOIN hotel_complex h ON h.complexId=b.complexId
       ORDER BY h.complexName,b.buildingName,w.wingSequence,CAST(rm.roomNumber AS INTEGER)''')
    trs=''.join(f'<tr><td><a href="/room/{r["roomId"]}">{e(r["roomNumber"])}</a></td><td>{e(r["complexName"])}</td><td>{e(r["buildingName"])} / {e(r["wingCode"])}</td><td>{e(r["roomCategory"])}</td><td>{e(r["sleepingCapacity"])}</td></tr>' for r in rows)
    return page('Rooms',f'<h2>Rooms</h2><div class="card"><table><thead><tr><th>Room</th><th>Property</th><th>Building / wing</th><th>Category</th><th>Sleeps</th></tr></thead><tbody>{trs}</tbody></table></div>')


def room(rid):
    rows=query('''SELECT rm.*,h.complexName,b.buildingName,w.wingCode,f.floorNumber FROM room rm
       JOIN floor f ON f.floorId=rm.floorId JOIN wing w ON w.wingId=f.wingId
       JOIN building b ON b.buildingId=w.buildingId JOIN hotel_complex h ON h.complexId=b.complexId WHERE rm.roomId=?''',(rid,))
    if not rows:return page('Not found','<h2>Room not found</h2>')
    r=rows[0]
    history=query('SELECT effectiveAt,roomStatus,statusNote FROM room_status_history WHERE roomId=? ORDER BY effectiveAt DESC LIMIT 5',(rid,))
    trs=''.join(f'<tr><td>{e(x["effectiveAt"])}</td><td>{e(x["roomStatus"])}</td><td>{e(x["statusNote"])}</td></tr>' for x in history)
    return page(f'Room {r["roomNumber"]}',f'''<h2>{e(r['complexName'])} · Room {e(r['roomNumber'])}</h2><p class="muted">{e(r['buildingName'])} / {e(r['wingCode'])} / Floor {e(r['floorNumber'])}</p><div class="grid"><div class="card"><h3>Category</h3>{e(r['roomCategory'])}</div><div class="card"><h3>Capacity</h3>Sleeps {e(r['sleepingCapacity'])}</div><div class="card"><h3>Base daily rate</h3>${float(r['baseDailyRate']):,.2f}</div></div><div class="card"><h3>Recent recorded status history</h3><table><thead><tr><th>Effective at</th><th>Status</th><th>Note</th></tr></thead><tbody>{trs}</tbody></table></div>''')


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        u=urlparse(self.path)
        parts=[p for p in u.path.split('/') if p]
        try:
            if not parts: html=overview()
            elif parts==['reservations']:html=reservations(parse_qs(u.query).get('q',[''])[0])
            elif len(parts)==2 and parts[0]=='reservation' and parts[1].isdigit():html=reservation(int(parts[1]))
            elif len(parts)==2 and parts[0]=='match' and parts[1].isdigit():html=match(int(parts[1]))
            elif parts==['rooms']:html=rooms()
            elif len(parts)==2 and parts[0]=='room' and parts[1].isdigit():html=room(int(parts[1]))
            else:html=page('Not found','<h2>Page not found</h2>')
            payload=html.encode('utf-8'); self.send_response(200)
            self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(payload)))
            self.end_headers();self.wfile.write(payload)
        except sqlite3.Error as exc:
            payload=page('Database error',f'<h2>Database error</h2><p>{e(exc)}</p>').encode()
            self.send_response(500);self.send_header('Content-Type','text/html; charset=utf-8')
            self.end_headers();self.wfile.write(payload)


if __name__=='__main__':
    if not DB.exists():raise SystemExit(f'Missing database: {DB}')
    port=int(os.environ.get('PORT','5000'))
    print(f'Last Resort Hotels running at http://0.0.0.0:{port}',flush=True)
    ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()
