# -*- coding: utf-8 -*-
import re
import secrets

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

RATE_API_PATH = '/api/isd_hr_adv/department/%s/rates'
AREA_API_PATH = '/api/isd_hr_adv/area/%s/rates'
AREA_REF_PATTERN = re.compile(r'^[A-Za-z0-9_-]{1,64}$')
TOKEN_MIN_LENGTH = 16


class HrDepartment(models.Model):
    _inherit = 'hr.department'

    rate_enabled = fields.Boolean(
        string='Rate', copy=False,
        help='Collect rates for this department from another website through the API.')
    rate_token = fields.Char(
        string='API Token', copy=False, groups='hr.group_hr_user',
        help='Sent by the other website with each rate. Generate one or type your own '
             '(at least %s characters).' % TOKEN_MIN_LENGTH)
    rate_api_url = fields.Char(string='API Link', compute='_compute_rate_api_url')
    rate_area_ref = fields.Char(
        string='Connect Area', copy=False, index=True,
        help='ID of the area (Khu vực) in the PhotoApp portal, for example 123. '
             'The app sends rates with this ID and they land in this department.')
    rate_area_api_url = fields.Char(string='Area API Link', compute='_compute_rate_api_url')
    rate_ids = fields.One2many('isd.hr.department.rate', 'department_id', string='Rates')
    rate_count = fields.Integer(string='Rate Count', compute='_compute_rate_stats')
    rate_average = fields.Float(string='Average Rate', compute='_compute_rate_stats', digits=(16, 1))

    @api.depends('rate_enabled', 'rate_area_ref')
    def _compute_rate_api_url(self):
        base_url = self.get_base_url() if self else ''
        for department in self:
            enabled = department.rate_enabled
            department.rate_api_url = (
                base_url + RATE_API_PATH % department._origin.id
                if enabled and department._origin.id else False)
            department.rate_area_api_url = (
                base_url + AREA_API_PATH % department.rate_area_ref
                if enabled and department.rate_area_ref else False)

    def _compute_rate_stats(self):
        groups = self.env['isd.hr.department.rate']._read_group(
            [('department_id', 'in', self.ids)], ['department_id'], ['__count', 'rate:avg'])
        stats = {department.id: (count, average) for department, count, average in groups}
        for department in self:
            department.rate_count, department.rate_average = stats.get(department.id, (0, 0.0))

    @api.constrains('rate_enabled', 'rate_token')
    def _check_rate_token(self):
        for department in self.sudo():
            token = department.rate_token or ''
            if department.rate_enabled and len(token.strip()) < TOKEN_MIN_LENGTH:
                raise ValidationError(_(
                    'The API token of %(department)s must have at least %(length)s characters.',
                    department=department.name, length=TOKEN_MIN_LENGTH))

    @api.constrains('rate_area_ref')
    def _check_rate_area_ref(self):
        for department in self:
            ref = department.rate_area_ref
            if not ref:
                continue
            if not AREA_REF_PATTERN.match(ref):
                raise ValidationError(_(
                    'Connect Area of %s may only have letters, digits, - and _ (up to 64).',
                    department.name))
            other = self.with_context(active_test=False).sudo().search(
                [('rate_area_ref', '=', ref), ('id', '!=', department.id)], limit=1)
            if other:
                raise ValidationError(_(
                    'Area %(area)s is already connected to %(department)s.',
                    area=ref, department=other.display_name))

    @api.model
    def _strip_area_ref(self, vals):
        if 'rate_area_ref' in vals:
            vals['rate_area_ref'] = (vals['rate_area_ref'] or '').strip() or False

    @api.model
    def _new_rate_token(self):
        return secrets.token_urlsafe(32)

    @api.onchange('rate_enabled')
    def _onchange_rate_enabled(self):
        if self.rate_enabled and not self.rate_token:
            self.rate_token = self._new_rate_token()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._strip_area_ref(vals)
            if vals.get('rate_token'):
                vals['rate_token'] = vals['rate_token'].strip()
            if vals.get('rate_enabled') and not vals.get('rate_token'):
                vals['rate_token'] = self._new_rate_token()
        return super().create(vals_list)

    def write(self, vals):
        self._strip_area_ref(vals)
        if 'rate_token' in vals and vals['rate_token']:
            vals['rate_token'] = vals['rate_token'].strip()
        if vals.get('rate_enabled') and not vals.get('rate_token'):
            # give a token first, so the check made by the write below passes
            for department in self.sudo().filtered(lambda d: not d.rate_token):
                super(HrDepartment, department).write({'rate_token': self._new_rate_token()})
        return super().write(vals)

    def action_generate_rate_token(self):
        for department in self:
            department.rate_token = self._new_rate_token()
        return True

    def action_open_rates(self):
        self.ensure_one()
        action = self.env['ir.actions.actions']._for_xml_id('isd_hr_adv.action_isd_hr_department_rate')
        action['domain'] = [('department_id', '=', self.id)]
        action['context'] = {'default_department_id': self.id}
        action['display_name'] = _('Rates of %s', self.name)
        return action
