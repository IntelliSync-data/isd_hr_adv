# -*- coding: utf-8 -*-
import json

from odoo.exceptions import ValidationError
from odoo.tests import HttpCase, tagged


@tagged('post_install', '-at_install')
class TestDepartmentRate(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.department = cls.env['hr.department'].create({
            'name': 'Rated Department',
            'rate_enabled': True,
            'rate_token': 'my-own-token-1234567890',
        })
        cls.url = '/api/isd_hr_adv/department/%s/rates' % cls.department.id

    def _post(self, payload, token='my-own-token-1234567890', url=None):
        headers = {'Content-Type': 'application/json'}
        if token:
            headers['Authorization'] = 'Bearer %s' % token
        return self.url_open(url or self.url, data=json.dumps(payload), headers=headers)

    def test_token_is_generated_and_link_shown(self):
        department = self.env['hr.department'].create({'name': 'New', 'rate_enabled': True})
        self.assertGreaterEqual(len(department.rate_token), 16)
        self.assertTrue(department.rate_api_url.endswith(
            '/api/isd_hr_adv/department/%s/rates' % department.id))
        other = self.env['hr.department'].create({'name': 'Off'})
        self.assertFalse(other.rate_token)
        self.assertFalse(other.rate_api_url)
        other.rate_enabled = True
        self.assertTrue(other.rate_token)
        old = other.rate_token
        other.action_generate_rate_token()
        self.assertNotEqual(other.rate_token, old)

    def test_short_token_refused(self):
        with self.assertRaises(ValidationError):
            self.department.rate_token = 'short'

    def test_api_creates_rate(self):
        response = self._post({'title': 'Good service', 'description': 'Fast and kind', 'rate': 4.5})
        self.assertEqual(response.status_code, 201, response.text)
        data = response.json()['data']
        self.assertEqual(data['title'], 'Good service', 'the department link keeps the title as sent')
        rate = self.env['isd.hr.department.rate'].browse(data['id'])
        self.assertEqual(rate.department_id, self.department)
        self.assertEqual(rate.title, 'Good service')
        self.assertEqual(rate.description, 'Fast and kind')
        self.assertEqual(rate.rate, 4.5)
        self.assertTrue(data['created_date'])
        self.assertEqual(self.department.rate_count, 1)
        self.assertEqual(response.headers.get('Access-Control-Allow-Origin'), '*')

    def test_api_token_in_header_or_body(self):
        response = self.url_open(self.url, data=json.dumps({'title': 'A', 'rate': 5}), headers={
            'Content-Type': 'application/json', 'X-Api-Token': 'my-own-token-1234567890'})
        self.assertEqual(response.status_code, 201, response.text)
        response = self._post({'title': 'B', 'rate': 3, 'token': 'my-own-token-1234567890'}, token=None)
        self.assertEqual(response.status_code, 201, response.text)
        response = self.url_open(self.url, data={
            'title': 'C', 'rate': '2', 'token': 'my-own-token-1234567890'})
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(self.department.rate_count, 3)
        self.assertAlmostEqual(self.department.rate_average, 3.3, places=1)

    def test_api_refuses(self):
        self.assertEqual(self._post({'title': 'A', 'rate': 5}, token='wrong-token-1234567890').status_code, 401)
        self.assertEqual(self._post({'title': 'A', 'rate': 5}, token=None).status_code, 401)
        self.assertEqual(self._post({'rate': 5}).status_code, 400)
        self.assertEqual(self._post({'title': 'A'}).status_code, 400)
        self.assertEqual(self._post({'title': 'A', 'rate': 'abc'}).status_code, 400)
        self.assertEqual(self._post({'title': 'A', 'rate': -1}).status_code, 400)
        self.assertEqual(self._post({'title': 'A', 'rate': 5}, url='/api/isd_hr_adv/department/999999/rates').status_code, 404)
        self.department.rate_enabled = False
        self.assertEqual(self._post({'title': 'A', 'rate': 5}).status_code, 404)
        self.assertEqual(self.department.rate_count, 0)

    def test_area_api(self):
        self.department.rate_area_ref = ' 123 '
        self.assertEqual(self.department.rate_area_ref, '123')
        self.assertTrue(self.department.rate_area_api_url.endswith('/api/isd_hr_adv/area/123/rates'))
        # same token typed on another department is fine
        other = self.env['hr.department'].create({
            'name': 'Other', 'rate_enabled': True,
            'rate_token': 'my-own-token-1234567890', 'rate_area_ref': '456'})
        response = self._post({'title': 'Booth', 'rate': 5}, url='/api/isd_hr_adv/area/123/rates')
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()['data']['title'], 'Booth - Rated Department')
        self.assertEqual(response.json()['data']['department_id'], self.department.id)
        self.assertEqual(response.json()['data']['area'], '123')
        response = self._post({'title': 'Booth', 'rate': 4}, url='/api/isd_hr_adv/area/456/rates')
        self.assertEqual(response.json()['data']['department_id'], other.id)
        self.assertEqual(self._post({'title': 'A', 'rate': 5}, url='/api/isd_hr_adv/area/999/rates').status_code, 404)
        self.assertEqual(self._post({'title': 'A', 'rate': 5}, token='wrong-token-1234567890',
                                    url='/api/isd_hr_adv/area/123/rates').status_code, 401)
        self.assertEqual(self.department.rate_count, 1)
        self.assertEqual(other.rate_count, 1)

    def test_area_ref_unique_and_clean(self):
        self.department.rate_area_ref = '123'
        with self.assertRaises(ValidationError):
            self.env['hr.department'].create({'name': 'Dup', 'rate_area_ref': '123'})
        with self.assertRaises(ValidationError):
            self.env['hr.department'].create({'name': 'Bad', 'rate_area_ref': '12/3'})
        self.department.rate_area_ref = ''
        self.assertFalse(self.department.rate_area_ref)
        self.env['hr.department'].create({'name': 'Now free', 'rate_area_ref': '123'})
