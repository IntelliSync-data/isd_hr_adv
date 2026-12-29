# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class HrDepartmentRate(models.Model):
    _name = 'isd.hr.department.rate'
    _description = 'Department Rate'
    _order = 'create_date desc, id desc'
    _rec_name = 'title'

    department_id = fields.Many2one(
        'hr.department', string='Department', required=True,
        index=True, ondelete='cascade')
    company_id = fields.Many2one(related='department_id.company_id', store=True)
    title = fields.Char(string='Title', required=True)
    description = fields.Text(string='Description')
    rate = fields.Float(string='Rate', required=True, digits=(16, 1), aggregator='avg')
    create_date = fields.Datetime(string='Created Date', readonly=True)

    @api.constrains('rate')
    def _check_rate(self):
        for record in self:
            if record.rate < 0:
                raise ValidationError(_('The rate cannot be negative.'))
