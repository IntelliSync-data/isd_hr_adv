# -*- coding: utf-8 -*-
import hmac
import json
import logging

from odoo import http
from odoo.exceptions import ValidationError
from odoo.http import request

_logger = logging.getLogger(__name__)

MAX_TITLE = 255
MAX_DESCRIPTION = 10000
CORS_HEADERS = [
    ('Access-Control-Allow-Origin', '*'),
    ('Access-Control-Allow-Methods', 'POST, OPTIONS'),
    ('Access-Control-Allow-Headers', 'Content-Type, Authorization, X-Api-Token'),
    ('Access-Control-Max-Age', '86400'),
]


def _answer(data, status=200):
    return request.make_json_response(data, headers=CORS_HEADERS, status=status)


def _error(status, message):
    return _answer({'success': False, 'error': message}, status=status)


class DepartmentRateApi(http.Controller):

    @http.route('/api/isd_hr_adv/department/<int:department_id>/rates', type='http',
                auth='public', methods=['POST', 'OPTIONS'], csrf=False, save_session=False)
    def department_rate_create(self, department_id, **kwargs):
        if request.httprequest.method == 'OPTIONS':
            return _answer({}, status=200)
        department = request.env(su=True)['hr.department'].browse(department_id).exists()
        return self._create_rate(department, kwargs, 'department %s' % department_id)

    @http.route('/api/isd_hr_adv/area/<string:area>/rates', type='http',
                auth='public', methods=['POST', 'OPTIONS'], csrf=False, save_session=False)
    def area_rate_create(self, area, **kwargs):
        """For the PhotoApp: the area ID of the portal is set as Connect Area on a department."""
        if request.httprequest.method == 'OPTIONS':
            return _answer({}, status=200)
        area = (area or '').strip()
        department = request.env(su=True)['hr.department'].search(
            [('rate_area_ref', '=', area)], limit=1) if area else None
        # the app does not know the area name: the department name is added to the title
        return self._create_rate(department, kwargs, 'area %s' % area, add_department=True)

    def _create_rate(self, department, kwargs, where, add_department=False):
        httpreq = request.httprequest
        data = dict(kwargs)
        if 'json' in (httpreq.mimetype or ''):
            try:
                body = json.loads(httpreq.get_data(as_text=True) or '{}')
            except ValueError:
                return _error(400, 'The body is not valid JSON.')
            if not isinstance(body, dict):
                return _error(400, 'The body must be a JSON object.')
            data.update(body)

        token = (httpreq.headers.get('X-Api-Token') or '').strip()
        auth = httpreq.headers.get('Authorization') or ''
        if not token and auth.lower().startswith('bearer '):
            token = auth[7:].strip()
        if not token:
            token = str(data.get('token') or '').strip()

        env = request.env(su=True)
        if not department or not department.rate_enabled:
            return _error(404, 'Department not found or rates are turned off.')
        if not token or not department.rate_token or not hmac.compare_digest(
                token.encode(), department.rate_token.encode()):
            _logger.warning('isd_hr_adv: rate for %s with a wrong token from %s',
                            where, httpreq.remote_addr)
            return _error(401, 'Wrong token.')

        title = str(data.get('title') or '').strip()
        description = data.get('description')
        description = str(description).strip() if description not in (None, False) else ''
        if not title:
            return _error(400, 'title is required.')
        if len(title) > MAX_TITLE:
            return _error(400, 'title must have at most %s characters.' % MAX_TITLE)
        if len(description) > MAX_DESCRIPTION:
            return _error(400, 'description must have at most %s characters.' % MAX_DESCRIPTION)
        raw_rate = data.get('rate')
        if raw_rate in (None, '') or isinstance(raw_rate, bool):
            return _error(400, 'rate is required.')
        try:
            rate = float(raw_rate)
        except (TypeError, ValueError):
            return _error(400, 'rate must be a number.')
        if rate != rate or rate in (float('inf'), float('-inf')):
            return _error(400, 'rate must be a number.')

        try:
            with env.cr.savepoint():
                record = env['isd.hr.department.rate'].create({
                    'department_id': department.id,
                    'title': '%s - %s' % (title, department.name) if add_department else title,
                    'description': description or False,
                    'rate': rate,
                })
        except ValidationError as e:
            return _error(400, str(e))

        return _answer({
            'success': True,
            'data': {
                'id': record.id,
                'department_id': department.id,
                'department': department.name,
                'area': department.rate_area_ref or '',
                'title': record.title,
                'description': record.description or '',
                'rate': record.rate,
                'created_date': record.create_date.strftime('%Y-%m-%d %H:%M:%S'),
            },
        }, status=201)
