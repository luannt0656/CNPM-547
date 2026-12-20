from datetime import timedelta
from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class HrVersion(models.Model):
    _name = 'hr.employee.version'
    _description = 'Employee Record Version History'
    _order = 'effective_date desc, id desc'

    employee_id = fields.Many2one('hr.employee', string='Employee', required=True, ondelete='cascade')
    parent_version_id = fields.Many2one(
        'hr.employee.version',
        string='Original Contract',
        domain="[('employee_id', '=', employee_id)]",
    )
    version_name = fields.Char(string='Version / Contract Label', required=True)
    effective_date = fields.Date(string='Effective / Start Date', default=fields.Date.context_today, required=True)
    end_date = fields.Date(string='End Date')
    job_title = fields.Char(string='Job Title')
    department_id = fields.Many2one('hr.department', string='Department')
    contract_terms = fields.Text(string='Contract Terms', required=True, default='Điều khoản lao động tiêu chuẩn.')
    signed_document = fields.Binary(string='Signed Contract File', attachment=True)
    signed_filename = fields.Char(string='File Name')
    is_both_signed = fields.Boolean(string='Both Parties Signed', default=False, copy=False)
    is_locked = fields.Boolean(string='Signed & Locked', default=False, copy=False)
    is_expiring_soon = fields.Boolean(string='Expiring Soon (30 Days)', compute='_compute_expiring_soon')
    change_reason = fields.Text(string='Change / Renewal Reason', required=True)

    @api.depends('end_date')
    def _compute_expiring_soon(self):
        today = fields.Date.today()
        limit_date = today + timedelta(days=30)
        for rec in self:
            rec.is_expiring_soon = bool(rec.end_date and today <= rec.end_date <= limit_date)

    @api.constrains('effective_date', 'end_date', 'parent_version_id')
    def _check_effective_date(self):
        for rec in self:
            if not rec.effective_date:
                raise ValidationError('Ngày hiệu lực phiên bản không được để trống.')
            if rec.end_date and rec.end_date < rec.effective_date:
                raise ValidationError('Ngày kết thúc hợp đồng phải lớn hơn hoặc bằng ngày bắt đầu.')
            if rec.parent_version_id and rec.parent_version_id.end_date and rec.effective_date <= rec.parent_version_id.end_date:
                raise ValidationError('Ngày bắt đầu bản gia hạn phải sau ngày kết thúc của hợp đồng gốc.')

    def action_confirm_signed(self):
        for rec in self:
            if not rec.signed_document or not rec.is_both_signed:
                raise UserError('Vui lòng đính kèm file hợp đồng và xác nhận đủ chữ ký hai bên.')
            rec.write({'is_locked': True})

    def write(self, vals):
        for rec in self:
            if rec.is_locked and any(f in vals for f in ['signed_document', 'effective_date', 'end_date', 'contract_terms']):
                raise UserError('Hợp đồng đã ký không được ghi đè file hoặc sửa nội dung. Vui lòng tạo bản gia hạn mới.')
        return super().write(vals)
