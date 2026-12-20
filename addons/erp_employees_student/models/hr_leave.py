from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class HrLeave(models.Model):
    _inherit = 'hr.leave'

    decision_reason = fields.Text(string='Lý do duyệt / từ chối')
    is_unavailable_planning = fields.Boolean(
        string='Không khả dụng trên Planning',
        compute='_compute_unavailable_planning',
        store=True,
    )
    schedule_reconciled = fields.Boolean(string='Đã đối soát lịch khi hủy', default=False)

    @api.depends('state')
    def _compute_unavailable_planning(self):
        for rec in self:
            rec.is_unavailable_planning = (rec.state == 'validate')

    @api.constrains('date_from', 'date_to', 'employee_id')
    def _check_leave_dates(self):
        for rec in self:
            if rec.date_from and rec.date_to and rec.date_from > rec.date_to:
                raise ValidationError('Ngày bắt đầu nghỉ phép không được lớn hơn ngày kết thúc.')
            if rec.date_from and rec.date_to and rec.employee_id:
                overlap = self.search_count([
                    ('id', '!=', rec.id),
                    ('employee_id', '=', rec.employee_id.id),
                    ('state', 'in', ['confirm', 'validate']),
                    ('date_from', '<=', rec.date_to),
                    ('date_to', '>=', rec.date_from),
                ])
                if overlap > 0:
                    raise ValidationError('Nhân viên đã có đơn nghỉ trùng trong khoảng thời gian này.')

    def action_approve(self):
        if not self.env.user.has_group('hr_holidays.group_hr_holidays_user'):
            raise AccessError('Chỉ người có quyền quản lý nghỉ phép mới được duyệt đơn.')
        return super().action_approve()

    def action_refuse(self):
        for rec in self:
            if rec.state == 'validate' and not rec.schedule_reconciled:
                raise UserError('Cần xác nhận đã đối soát lịch trước khi hủy đơn nghỉ đã duyệt.')
            if not rec.decision_reason:
                raise UserError('Vui lòng nhập lý do từ chối đơn nghỉ.')
        return super().action_refuse()
