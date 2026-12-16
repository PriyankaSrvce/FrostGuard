"""Cyber-risk signals read from the audit trail (plan item B14). Pure functions over audit rows: {'actor','action','detail','created_at'}.
These limits are POLICY, not experiment results: the project holds no real attack telemetry to calibrate them against, so they are written
here in the open, set by the team, and shown in every alert reason. The failed-login limit equals the sign-in lock-out in backend/app.py."""
from collections import defaultdict
from datetime import timedelta

POLICY = {
    'failed_logins': 10,              # same as LOGIN_MAX_FAILURES; this many failures for one account inside the window
    'failed_login_window_min': 15,    # same as LOGIN_WINDOW_SECONDS / 60
    'office_hours': (6, 20),          # releases outside 06:00-20:00 server time are flagged
    'privileged_roles': ('admin', 'operator'),
}

def failed_login_bursts(rows, policy=POLICY):
    by_actor = defaultdict(list)
    for r in rows:
        if r['action'] == 'login_failed':
            by_actor[r['actor']].append(r['created_at'])
    out = []
    window = timedelta(minutes=policy['failed_login_window_min'])
    for actor, times in by_actor.items():
        times.sort()
        for i, t in enumerate(times):
            n = sum(1 for u in times[i:] if u - t <= window)
            if n >= policy['failed_logins']:
                out.append({'rule': 'failed_login_burst', 'actor': actor, 'at': t, 'severity': 'high',
                            'reason': f"{n} failed sign-ins for '{actor}' within {policy['failed_login_window_min']} minutes (policy limit {policy['failed_logins']})."})
                break
    return out

def off_hours_releases(rows, policy=POLICY):
    lo, hi = policy['office_hours']; out = []
    for r in rows:
        if r['action'] == 'quarantine_transition' and str(r.get('detail', '')).endswith('-> released') and not lo <= r['created_at'].hour < hi:
            out.append({'rule': 'off_hours_release', 'actor': r['actor'], 'at': r['created_at'], 'severity': 'high',
                        'reason': f"Quarantine release by '{r['actor']}' at {r['created_at']:%H:%M}, outside {lo:02d}:00-{hi:02d}:00."})
    return out

def privileged_role_changes(rows, policy=POLICY):
    """Needs a 'role_change' audit action with detail 'old -> new'. The app has no user-management screen yet (plan item C20), so this finds nothing until it does."""
    out = []
    for r in rows:
        if r['action'] == 'role_change' and str(r.get('detail', '')).split('->')[-1].strip() in policy['privileged_roles']:
            out.append({'rule': 'privileged_role_change', 'actor': r['actor'], 'at': r['created_at'], 'severity': 'high',
                        'reason': f"Role change recorded by '{r['actor']}': {r['detail']}."})
    return out

def scan(rows, policy=POLICY):
    return failed_login_bursts(rows, policy) + off_hours_releases(rows, policy) + privileged_role_changes(rows, policy)
