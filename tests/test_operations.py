import json
import unittest
from copy import deepcopy
from pathlib import Path

from operations import (confirm_visit_update, project_calendar, record_daily_earnings,
                        recovery_snapshot, summarize, visit_margin_before_operating_expenses)


ROOT = Path(__file__).resolve().parents[1]


class OperationTests(unittest.TestCase):
    def setUp(self):
        self.store = json.loads((ROOT / 'sample-data' / 'operation.json').read_text())
        self.settings = {'time_zone': 'UTC', 'start': '10:00', 'end': '14:00'}

    def calendar(self, events=None, store=None):
        return project_calendar(store or self.store, events or [], today='2030-05-06', settings=self.settings)

    def day(self):
        return {'id': 'worker-day-001', 'date': '2030-05-06', 'worker': 'Helper A',
                'client_ids': ['customer-001', 'customer-002'], 'earned_units': 80, 'paid_units': None}

    def test_visit_override_preserves_client_defaults_and_history(self):
        changed = confirm_visit_update(self.store, 'visit-001', {'amount_charged_units': 240}, confirmed=True)
        self.assertEqual(changed['visits'][0]['amount_charged_units'], 240)
        self.assertEqual(changed['clients'][0]['usual_charge_units'], 200)
        self.assertEqual(changed['history'][0]['previous']['amount_charged_units'], 220)
        self.assertEqual(self.store['visits'][0]['amount_charged_units'], 220)

    def test_unconfirmed_or_unknown_updates_fail(self):
        with self.assertRaises(ValueError):
            confirm_visit_update(self.store, 'visit-001', {'amount_charged_units': 240})
        with self.assertRaises(ValueError):
            confirm_visit_update(self.store, 'visit-001', {'client_id': 'customer-002'}, confirmed=True)
        with self.assertRaises(ValueError):
            confirm_visit_update(self.store, 'absent', {'amount_charged_units': 240}, confirmed=True)

    def test_duplicate_record_identity_blocks_update(self):
        self.store['visits'].append(deepcopy(self.store['visits'][0]))
        with self.assertRaises(ValueError):
            confirm_visit_update(self.store, 'visit-001', {'amount_charged_units': 240}, confirmed=True)

    def test_unknown_amount_is_not_replaced_by_default(self):
        self.store['visits'][3]['amount_charged_units'] = None
        result = summarize(self.store)
        self.assertIn({'total': 'billed_units', 'record_id': 'visit-004'}, result['missing_amounts'])
        self.assertIsNone(visit_margin_before_operating_expenses(self.store['visits'][3]))

    def test_completion_and_payment_are_distinct(self):
        result = summarize(self.store)
        self.assertEqual(result['completed_visits'], 1)
        self.assertEqual(result['known_totals']['billed_units'], '180')
        self.assertEqual(result['known_totals']['received_units'], '0')
        self.assertIn({'total': 'received_units', 'record_id': 'visit-004'}, result['missing_amounts'])
        changed = confirm_visit_update(self.store, 'visit-004', {'payment_received_units': 90}, confirmed=True)
        self.assertEqual(summarize(changed)['known_totals']['received_units'], '90')

    def test_nonfinite_and_negative_amounts_are_rejected(self):
        for number in (-1, 'NaN', 'Infinity'):
            with self.assertRaises(ValueError):
                confirm_visit_update(self.store, 'visit-001', {'amount_charged_units': number}, confirmed=True)

    def test_day_rate_recorded_once_for_multiple_visits(self):
        changed = record_daily_earnings(self.store, self.day(), confirmed=True)
        again = record_daily_earnings(changed, self.day(), confirmed=True)
        self.assertEqual(len(again['worker_days']), 1)
        self.assertEqual(summarize(again)['known_totals']['earned_units'], '80')
        self.assertEqual(summarize(again)['known_totals']['paid_units'], '0')
        self.assertEqual(again['worker_days'][0]['client_ids'], ['customer-001', 'customer-002'])

    def test_day_earnings_require_confirmation_and_known_clients(self):
        with self.assertRaises(ValueError):
            record_daily_earnings(self.store, self.day())
        changed = self.day()
        changed['client_ids'] = ['unknown-client']
        with self.assertRaises(ValueError):
            record_daily_earnings(self.store, changed, confirmed=True)

    def test_daily_payment_update_retains_previous_record(self):
        store = record_daily_earnings(self.store, self.day(), confirmed=True)
        changed = self.day()
        changed['paid_units'] = 80
        result = record_daily_earnings(store, changed, confirmed=True)
        self.assertIsNone(result['history'][0]['previous']['paid_units'])
        self.assertEqual(summarize(result)['known_totals']['paid_units'], '80')

    def test_one_event_per_visit_even_for_same_client_and_day(self):
        result = self.calendar()
        self.assertEqual(result['report']['created'], 3)
        self.assertEqual(len({event['source_marker'] for event in result['events']}), 3)

    def test_repeated_calendar_projection_is_idempotent(self):
        first = self.calendar()
        second = self.calendar(first['events'])
        self.assertEqual(second['report']['created'], 0)
        self.assertEqual(second['report']['updated'], 0)
        self.assertEqual(second['report']['already_current'], 3)
        self.assertEqual(second['events'], first['events'])

    def test_calendar_contains_no_financial_values_or_notes(self):
        self.store['visits'][0]['notes'] = 'Private billing instructions'
        events = self.calendar()['events']
        for event in events:
            self.assertEqual(set(event), {'title', 'date', 'start', 'end', 'time_zone', 'source_marker', 'description'})
        body = json.dumps(events)
        self.assertNotIn('billing', body)
        self.assertNotIn('charged', body)
        self.assertNotIn('earned', body)

    def test_cancellation_keeps_event_and_unrelated_events(self):
        first = self.calendar()['events']
        unrelated = {'title': 'Example unrelated appointment', 'date': '2030-05-06'}
        first.append(unrelated)
        self.store['visits'][0]['status'] = 'cancelled'
        result = self.calendar(first)
        self.assertEqual(len(result['events']), 4)
        self.assertTrue(result['events'][0]['title'].startswith('Cancelled - '))
        self.assertIn(unrelated, result['events'])
        self.assertEqual(result['report']['updated'], 1)

    def test_missing_date_and_outside_window_are_handled(self):
        self.store['visits'][0]['date'] = None
        self.store['visits'][1]['date'] = '2030-07-01'
        self.assertEqual(self.calendar()['report']['missing_information'], 1)
        self.assertEqual(self.calendar()['report']['created'], 1)

    def test_ambiguous_markers_and_unmarked_matches_need_review(self):
        event = self.calendar()['events'][0]
        result = self.calendar([event, deepcopy(event)])
        self.assertEqual(result['report']['problems'], 1)
        legacy = {'title': event['title'], 'date': event['date']}
        result = self.calendar([legacy])
        self.assertEqual(result['report']['problems'], 2)
        self.assertIn(legacy, result['events'])

    def test_snapshot_preserves_relations_and_partial_status(self):
        schema = json.loads((ROOT / 'schema' / 'notion-structure.example.json').read_text())
        store = record_daily_earnings(self.store, self.day(), confirmed=True)
        snapshot = recovery_snapshot(store, schema)
        self.assertEqual(snapshot['manifest']['records']['visits'], 4)
        self.assertEqual(len(snapshot['relations']), 6)
        self.assertEqual(snapshot['data'], store)
        store.pop('expenses')
        partial = recovery_snapshot(store, schema)
        self.assertEqual(partial['manifest']['status'], 'Partial')
        self.assertEqual(partial['manifest']['missing_collections'], ['expenses'])

    def test_margin_is_before_other_expenses(self):
        margin = visit_margin_before_operating_expenses(self.store['visits'][0])
        self.assertEqual(str(margin), '180')
        self.assertEqual(summarize(self.store)['receipts_missing'], ['expense-001'])

    def test_schema_preserves_known_gaps_and_relation_targets(self):
        schema = json.loads((ROOT / 'schema' / 'notion-structure.example.json').read_text())
        sources = schema['databases']
        self.assertEqual(len(sources), 4)
        workers = {item['name']: item for item in sources['Workers']['properties']}
        self.assertEqual(workers['Houses Done']['target'], 'Clients')
        jobs = {item['name']: item for item in sources['Jobs Log']['properties']}
        self.assertEqual(jobs['Net Profit']['expression'], 'UNKNOWN')
        self.assertEqual(schema['application_binding'], 'UNKNOWN')


if __name__ == '__main__':
    unittest.main()
