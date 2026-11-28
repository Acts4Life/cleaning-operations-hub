"""Offline reference rules for a small cleaning operation; no service connections."""
from __future__ import annotations

from copy import deepcopy
from datetime import date, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo


def _record(records, identifier):
    matches = [row for row in records if row['id'] == identifier]
    if len(matches) != 1:
        raise ValueError('Expected one existing record for this identifier')
    return matches[0]


def _amount(value):
    if value is None:
        return None
    number = Decimal(str(value))
    if not number.is_finite() or number < 0:
        raise ValueError('Amounts must be finite and nonnegative')
    return number


def confirm_visit_update(store, visit_id, changes, *, confirmed=False):
    """Update one existing visit on confirmation, retaining prior values in history."""
    if not confirmed:
        raise ValueError('Owner confirmation required')
    allowed = {'date', 'status', 'amount_charged_units', 'helper_a_units',
               'helper_b_units', 'completion_confirmed', 'payment_received_units'}
    if not changes or set(changes) - allowed:
        raise ValueError('Unsupported visit change')
    result = deepcopy(store)
    visit = _record(result['visits'], visit_id)
    for field, value in changes.items():
        if field == 'date':
            date.fromisoformat(value)
        elif field == 'status' and value not in {'scheduled', 'completed', 'cancelled'}:
            raise ValueError('Unknown visit status')
        elif field.endswith('_units'):
            _amount(value)
        elif field == 'completion_confirmed' and not isinstance(value, bool):
            raise ValueError('Completion confirmation must be explicit')
    result.setdefault('history', []).append({
        'kind': 'confirmed_visit_update', 'record_id': visit_id,
        'previous': deepcopy(visit), 'changes': deepcopy(changes),
    })
    visit.update(changes)
    return result


def record_daily_earnings(store, row, *, confirmed=False):
    """Store an agreed day amount once, independent of the number of visits."""
    if not confirmed:
        raise ValueError('Owner confirmation required')
    required = {'id', 'date', 'worker', 'client_ids', 'earned_units', 'paid_units'}
    if set(row) != required:
        raise ValueError('A complete daily earnings record is required')
    date.fromisoformat(row['date'])
    if _amount(row['earned_units']) is None:
        raise ValueError('Agreed earnings must be supplied')
    _amount(row['paid_units'])
    clients = {item['id'] for item in store['clients']}
    if not set(row['client_ids']) <= clients:
        raise ValueError('Unknown client reference')
    result = deepcopy(store)
    logs = result['worker_days']
    matches = [item for item in logs if (item['worker'], item['date']) == (row['worker'], row['date'])]
    if len(matches) > 1:
        raise ValueError('Ambiguous daily earnings records')
    if matches:
        if matches[0]['id'] != row['id']:
            raise ValueError('Keep the existing daily record identifier')
        if matches[0] == row:
            return result
        result.setdefault('history', []).append({
            'kind': 'confirmed_daily_earnings_update', 'record_id': row['id'],
            'previous': deepcopy(matches[0]), 'changes': deepcopy(row),
        })
        matches[0].update(deepcopy(row))
    else:
        if any(item['id'] == row['id'] for item in logs):
            raise ValueError('Daily record identifier already belongs to another day')
        logs.append(deepcopy(row))
    return result


def visit_margin_before_operating_expenses(visit):
    """Documented arithmetic only; not a reproduction of an unavailable formula."""
    numbers = [_amount(visit.get(field)) for field in (
        'amount_charged_units', 'helper_a_units', 'helper_b_units')]
    if any(number is None for number in numbers):
        return None
    return numbers[0] - numbers[1] - numbers[2]


def summarize(store):
    """Separate billed, received, earned, paid and expenses; surface unknown values."""
    totals = {}
    missing = []
    def total(name, records, field):
        values = []
        for record in records:
            number = _amount(record.get(field))
            if number is None:
                missing.append({'total': name, 'record_id': record['id']})
            else:
                values.append(number)
        totals[name] = str(sum(values, Decimal('0')))
    completed = [row for row in store['visits'] if row.get('completion_confirmed') is True]
    total('billed_units', completed, 'amount_charged_units')
    total('received_units', completed, 'payment_received_units')
    total('earned_units', store['worker_days'], 'earned_units')
    total('paid_units', store['worker_days'], 'paid_units')
    total('expense_units', store['expenses'], 'amount_units')
    return {'known_totals': totals, 'missing_amounts': missing,
            'completed_visits': len(completed),
            'scheduled_visits': sum(row['status'] == 'scheduled' for row in store['visits']),
            'receipts_missing': [row['id'] for row in store['expenses'] if row['receipt_available'] is not True]}


def project_calendar(store, existing_events, *, today, settings):
    """Build an in-memory event projection; never write an external calendar.

    Match source markers only. Similar titles or dates without an exact marker are
    conflicts for an operator rather than permission to edit someone else's event.
    """
    current = date.fromisoformat(today)
    lower, upper = current - timedelta(days=2), current + timedelta(days=30)
    zone = settings['time_zone']
    # Validate the IANA name before projecting even an empty schedule.
    try:
        ZoneInfo(zone)
    except Exception as error:
        if zone != 'UTC':
            raise ValueError('An available IANA time zone is required') from error
    start = time.fromisoformat(settings['start'])
    end = time.fromisoformat(settings['end'])
    if end <= start:
        raise ValueError('Demo convention requires an end after start on the same day')
    clients = {row['id']: row for row in store['clients']}
    events = deepcopy(existing_events)
    report = {name: 0 for name in ('created', 'updated', 'already_current', 'missing_information', 'problems')}
    for visit in store['visits']:
        if not visit.get('date'):
            report['missing_information'] += 1
            continue
        day = date.fromisoformat(visit['date'])
        if not lower <= day <= upper:
            continue
        if visit['status'] not in {'scheduled', 'cancelled'}:
            continue
        client = clients.get(visit.get('client_id'))
        if not client:
            report['missing_information'] += 1
            continue
        marker = 'NOTION-SYNC: ' + visit['id']
        matches = [index for index, event in enumerate(events) if event.get('source_marker') == marker]
        if len(matches) > 1:
            report['problems'] += 1
            continue
        if visit['status'] == 'cancelled' and not matches:
            continue
        title = ('Cancelled - ' if visit['status'] == 'cancelled' else '') + 'Work - ' + client['name']
        desired = {
            'title': title, 'date': day.isoformat(),
            'start': start.isoformat(timespec='minutes'), 'end': end.isoformat(timespec='minutes'),
            'time_zone': zone, 'source_marker': marker,
            'description': '1. Review the confirmed visit details in the source.\n\n' + marker,
        }
        if matches:
            index = matches[0]
            if events[index] == desired:
                report['already_current'] += 1
            else:
                events[index] = desired
                report['updated'] += 1
        else:
            # Search without writing: ambiguous legacy matches are reported.
            similar = [event for event in events if event.get('date') == desired['date']
                       and event.get('title') == title and not event.get('source_marker')]
            if similar:
                report['problems'] += 1
                continue
            events.append(desired)
            report['created'] += 1
    return {'events': events, 'report': report}


def recovery_snapshot(store, schema):
    """Return recoverable demo data/schema/relations with honest completeness counts."""
    expected = ('clients', 'visits', 'worker_days', 'expenses')
    missing = [name for name in expected if name not in store]
    relations = []
    for row in store.get('visits', []):
        relations.append({'source': row['id'], 'property': 'client_id', 'target': row['client_id']})
    for row in store.get('worker_days', []):
        relations.extend({'source': row['id'], 'property': 'client_ids', 'target': target}
                         for target in row['client_ids'])
    return {'data': deepcopy(store), 'schema': deepcopy(schema), 'relations': relations,
            'manifest': {'status': 'Partial' if missing else 'Successful demo snapshot',
                         'records': {name: len(store.get(name, [])) for name in expected},
                         'missing_collections': missing,
                         'scope': 'Local synthetic fixture only; no external workspace was backed up',
                         'cloud_copy': 'Manual download/copy remains an operator step'}}
