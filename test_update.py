from datetime import date, timedelta
import unittest
from xml.etree import ElementTree

from update import Calendar, render, summarize


class ProfileTests(unittest.TestCase):
    def test_streak_and_leap_day(self):
        start = date(2024, 2, 28)
        days = {start + timedelta(days=i): n for i, n in enumerate([1, 2, 3, 0, 1])}
        months, weekdays, longest, current, active = summarize(days)
        self.assertEqual((months[1:3], sum(weekdays), longest, current, active),
                         ([3, 4], 7, 3, 1, 4))
        self.assertEqual(summarize({start: 0})[3], 0)

    def test_calendar_matches_dates_by_id(self):
        parser = Calendar()
        parser.feed('<td data-date="2026-01-01" id="a"></td><td id="b" data-date="2026-01-02"></td>'
                    '<tool-tip for="b">No contributions on Jan 2</tool-tip>'
                    '<tool-tip for="a">1 contribution on Jan 1</tool-tip>')
        start = date(2026, 1, 1)
        self.assertEqual(list(parser.days(start, date(2026, 1, 2)).values()), [1, 0])
        with self.assertRaises(KeyError):
            parser.days(start, date(2026, 1, 3))

    def test_empty_year_and_escaping(self):
        for commits in [{}, {'A&B': 1}]:
            for card in render({date(2027, 1, 1): 0}, [], 0, commits, 0, 0):
                ElementTree.fromstring(card)
                self.assertNotIn('2026', card)


class GraphTests(unittest.TestCase):
    def test_grid_and_animation(self):
        from update import contribution_graph
        start = date(2028, 1, 1)
        days = {start + timedelta(days=i): i % 6 for i in range(366)}
        graph = ElementTree.fromstring(contribution_graph(days))
        self.assertEqual(len(graph.findall('.//{*}title')), 366)
        self.assertEqual(graph.findall('.//{*}title')[-1].text, '2028-12-31: 5')
        motion = graph.find('.//{*}animateMotion')
        self.assertEqual(motion.get('path'), graph.find('.//{*}path').get('d'))
        self.assertEqual(motion.get('dur'), graph.find('.//{*}animate').get('dur'))

    def test_new_year(self):
        from update import contribution_graph
        graph = contribution_graph({date(2027, 1, 1): 0})
        self.assertIn('0 contributions', graph)
        self.assertEqual(graph.count('<title>'), 1)
