from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class HrHandover(models.Model):
    _name = 'hr.handover'
    _description = 'Employee Handover Checklist'
    _order = 'id desc'

    name = fields.Char(string='Title', required=True)
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    receiver_id = fields.Many2one('hr.employee', string='Handed Over To', required=True)
    handover_date = fields.Date(string='Handover Date', default=fields.Date.context_today, required=True)
    is_completed = fields.Boolean(string='Confirmed Handover Done', default=False)
    pending_notes = fields.Text(string='Pending Items')
    notes = fields.Text(string='Checklist / Notes', required=True)
    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('in_progress', 'In Progress'),
            ('done', 'Done'),
            ('cancelled', 'Cancelled'),
        ],
        string='Status',
        default='draft',
        required=True,
    )

    @api.constrains('employee_id', 'receiver_id')
    def _check_receiver(self):
        for rec in self:
            if rec.receiver_id and rec.employee_id == rec.receiver_id:
                raise ValidationError('Người nhận bàn giao không được trùng với nhân viên bàn giao.')

    def action_start(self):
        self.write({'state': 'in_progress'})

    def action_done(self):
        if not self.env.user.has_group('hr.group_hr_manager'):
            raise AccessError('Chỉ quản lý nhân sự mới có quyền xác nhận đóng hồ sơ và thu hồi quyền.')
        for rec in self:
            if not rec.is_completed:
                raise UserError('Vui lòng tick xác nhận đã bàn giao xong trước khi hoàn tất.')
            subordinates = self.env['hr.employee'].search([('parent_id', '=', rec.employee_id.id)])
            if subordinates:
                subordinates.write({'parent_id': rec.receiver_id.id})
            if rec.employee_id.user_id:
                rec.employee_id.user_id.write({'active': False})
            rec.employee_id.write({'active': False})
        self.write({'state': 'done'})

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_reset_draft(self):
        self.write({'state': 'draft'})
