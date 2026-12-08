import io
import json
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import candles


def bar(opened, interval='15m', **changes):
    size = {'15m': 900, '1d': 86400}[interval]
    return dict(dict(t=opened*1000, T=(opened+size)*1000-1, s='BTC', i=interval,
                     o='10', h='14', l='9', c='12'), **changes)


class CandleTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'candles'
        p = patch.object(candles, 'ROOT', self.root)
        p.start()
        self.addCleanup(p.stop)

    def fetch(self, response, now=3601, interval='15m'):
        with patch('time.time', return_value=now), patch('urllib.request.urlopen') as send:
            if isinstance(response, Exception):
                send.side_effect = response
            else:
                send.return_value.__enter__.return_value = io.BytesIO(json.dumps(response).encode())
            candles.refresh(interval)
            req = send.call_args.args[0]
            self.assertEqual(req.full_url, 'https://api.hyperliquid.xyz/info')
            self.assertEqual(req.get_method(), 'POST')
            self.assertGreater(send.call_args.kwargs['timeout'], 0)
            return json.loads(req.data)

    def test_dashboard_can_read_before_bootstrap_without_network(self):
        with patch('urllib.request.urlopen', side_effect=AssertionError('unexpected network')):
            self.assertEqual(candles.load('15m'), [])
            with self.assertRaises(ValueError):
                candles.load('../dashboard')

    def test_bootstrap_includes_all_returned_closed_history(self):
        q = self.fetch([bar(2700), bar(1800), bar(2700), bar(3600)])
        self.assertEqual(q, {'type': 'candleSnapshot', 'req': {'coin': 'BTC', 'interval': '15m',
                                                                'startTime': 0, 'endTime': 3599999}})
        self.assertEqual(candles.load('15m'), [[1800, 10, 14, 9, 12], [2700, 10, 14, 9, 12]])
        self.assertEqual(self.root.stat().st_mode & 0o077, 0)
        self.assertEqual((self.root/'15m.json').stat().st_mode & 0o077, 0)

    def test_daily_refresh_merges_increment_with_older_history(self):
        d = 86400
        self.fetch([bar(d, '1d'), bar(2*d, '1d')], 3*d, '1d')
        q = self.fetch([bar(2*d, '1d', c='13'), bar(3*d, '1d')], 4*d, '1d')
        self.assertEqual(q['req']['startTime'], 2*d*1000)
        self.assertEqual(candles.load('1d'), [[d, 10, 14, 9, 12], [2*d, 10, 14, 9, 13],
                                              [3*d, 10, 14, 9, 12]])

    def test_failed_refresh_preserves_previous_file(self):
        self.fetch([bar(2700)])
        path = self.root / '15m.json'
        before = path.read_bytes()
        for bad in (TimeoutError(), [], {}, [bar(2700)], [bar(2700), bar(4500)],
                    *([bar(2700), bar(3600, **changes)] for changes in
                      ({'h': '8'}, {'l': 0}, {'o': 'nan'}, {'c': 'inf'}, {'l': True},
                       {'s': 'ETH'}, {'i': '1d'}, {'T': 0}, {'t': 3600001}))):
            with self.subTest(bad=bad), self.assertRaises((OSError, ValueError)):
                self.fetch(bad, 5401 if bad == [bar(2700), bar(4500)] else 4501)
            self.assertEqual(path.read_bytes(), before)
        with patch('os.replace', side_effect=OSError('simulated disk failure')), self.assertRaises(OSError):
            self.fetch([bar(2700), bar(3600)], 4501)
        self.assertEqual(path.read_bytes(), before)

    def test_cli_attempts_daily_even_when_15m_fails(self):
        with patch.object(candles, 'refresh', side_effect=[TimeoutError('timeout'), [[86400, 1, 1, 1, 1]]]) as refresh, \
             redirect_stderr(io.StringIO()) as err, redirect_stdout(io.StringIO()) as out:
            self.assertNotEqual(candles.main(), 0)
        self.assertEqual([call.args[0] for call in refresh.call_args_list], ['15m', '1d'])
        self.assertIn('timeout', err.getvalue())
        self.assertIn('1d', out.getvalue())
