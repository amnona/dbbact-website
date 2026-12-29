"""Regression coverage for experiment list links, using a synthetic API response."""
import importlib.util
from html.parser import HTMLParser
from pathlib import Path
from types import ModuleType
import unittest
from unittest.mock import Mock, patch

from flask import Flask


class ExperimentLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.current = None
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        if tag == 'a':
            href = dict(attrs).get('href', '')
            if '/exp_info/' in href:
                self.current = [href, '']

    def handle_data(self, data):
        if self.current is not None:
            self.current[1] += data

    def handle_endtag(self, tag):
        if tag == 'a' and self.current is not None:
            self.links.append(tuple(self.current))
            self.current = None


class ExperimentListTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # The list route does not use the optional Calour analysis integrations.
        # Load a separate module so these stubs don't affect other routes/tests.
        root = Path(__file__).resolve().parents[1] / 'dbbact_website'
        spec = importlib.util.spec_from_file_location(
            'dbbact_website._experiment_list_test', root / 'Site_Main_Flask.py'
        )
        cls.site = importlib.util.module_from_spec(spec)
        dbbact_calour = ModuleType('dbbact_calour')
        dbbact_calour.dbbact = ModuleType('dbbact_calour.dbbact')
        with patch.dict('sys.modules', {
            'calour': ModuleType('calour'),
            'dbbact_calour': dbbact_calour,
            'dbbact_calour.dbbact': dbbact_calour.dbbact,
        }):
            spec.loader.exec_module(cls.site)
        cls.app = Flask(__name__, template_folder=str(root / 'templates'))
        cls.app.register_blueprint(cls.site.Site_Main_Flask_Obj, url_prefix='/db')
        cls.app.testing = True

    def fetch_list(self, explist):
        response = Mock(status_code=200)
        response.json.return_value = {'explist': explist}
        with patch.object(self.site.requests, 'get', return_value=response), \
                patch.object(self.site, 'render_header', return_value=''):
            return self.app.test_client().get('/db/experiments_list')

    def test_name_and_id_link_to_same_experiment(self):
        response = self.fetch_list([
            [17, [['name', 'Soil & roots'], ['name', 'Second title'], ['description', 'Private note']]],
            [22, [['description', 'Unnamed study']]],
        ])
        self.assertEqual(response.status_code, 200)
        parser = ExperimentLinks()
        parser.feed(response.get_data(as_text=True))
        self.assertEqual(parser.links, [
            ('/db/exp_info/17', '17'),
            ('/db/exp_info/17', 'Soil & roots'),
            ('/db/exp_info/17', 'Second title'),
            ('/db/exp_info/22', '22'),
        ])
        self.assertNotIn('Private note', response.get_data(as_text=True))
        self.assertNotIn('Unnamed study', response.get_data(as_text=True))

    def test_experiment_name_is_escaped_not_rendered_as_html(self):
        name = '<img src=x onerror="alert(1)"> & study'
        response = self.fetch_list([[42, [['name', name]]]])
        parser = ExperimentLinks()
        parser.feed(response.get_data(as_text=True))
        self.assertEqual(parser.links, [
            ('/db/exp_info/42', '42'),
            ('/db/exp_info/42', name),
        ])
        self.assertNotIn('img', parser.tags)

    def test_empty_experiment_list_preserves_error(self):
        response = self.fetch_list([])
        self.assertEqual(response.status_code, 400)
        self.assertIn('no experiments found', response.get_data(as_text=True))


if __name__ == '__main__':
    unittest.main()
