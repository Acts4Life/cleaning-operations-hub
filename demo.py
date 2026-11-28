"""Run a fictional end-to-end example without accounts or network access."""
import json
from pathlib import Path

from operations import confirm_visit_update, project_calendar, record_daily_earnings, recovery_snapshot, summarize


def main():
    root = Path(__file__).resolve().parent
    store = json.loads((root / 'sample-data' / 'operation.json').read_text(encoding='utf-8'))
    template = json.loads((root / 'template.example.json').read_text(encoding='utf-8'))
    schema = json.loads((root / 'schema' / 'notion-structure.example.json').read_text(encoding='utf-8'))
    changed = confirm_visit_update(store, 'visit-001', {'amount_charged_units': 240}, confirmed=True)
    first = project_calendar(changed, [], today='2030-05-06', settings=template['schedules']['calendar_demo'])
    second = project_calendar(changed, first['events'], today='2030-05-06', settings=template['schedules']['calendar_demo'])
    day = {'id': 'worker-day-001', 'date': '2030-05-06', 'worker': 'Helper A',
           'client_ids': ['customer-001', 'customer-002'], 'earned_units': 80, 'paid_units': None}
    changed = record_daily_earnings(changed, day, confirmed=True)
    print(json.dumps({
        'example': 'Entirely fictional; amounts are arbitrary demonstration units',
        'client_default_unchanged': changed['clients'][0]['usual_charge_units'],
        'visit_specific_charge': changed['visits'][0]['amount_charged_units'],
        'calendar_first_run': first['report'], 'calendar_repeat': second['report'],
        'calendar_events': second['events'], 'operation_summary': summarize(changed),
        'backup_manifest': recovery_snapshot(changed, schema)['manifest'],
    }, indent=2))


if __name__ == '__main__':
    main()
