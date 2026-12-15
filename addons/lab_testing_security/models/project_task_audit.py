from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class LabAuditRecord(models.Model):
    _name = 'lab.audit.record'
    _description = 'Lab Security & Testing Audit Record'

    name = fields.Char(string='Title', required=True)
    budget = fields.Float(string='Budget', default=0.0)
    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('approved', 'Approved'),
            ('cancelled', 'Cancelled'),
        ],
        string='Status',
        default='draft',
        required=True,
    )
    owner_id = fields.Many2one(
        'res.users',
        string='Responsible User',
        default=lambda self: self.env.user,
        required=True,
    )

    @api.constrains('budget')
    def _check_budget(self):
        for record in self:
            if record.budget < 0:
                raise ValidationError('Budget cannot be negative.')

    def action_approve(self):
        for record in self:
            if record.state == 'cancelled':
                raise UserError('Cancelled records cannot be approved.')
            record.state = 'approved'

    def action_cancel(self):
        for record in self:
            if record.state == 'approved':
                raise UserError('Approved records cannot be cancelled.')
            record.state = 'cancelled'
