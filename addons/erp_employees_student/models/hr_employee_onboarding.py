from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, AccessError

class HrOnboardingDocument(models.Model):
    _name = 'hr.onboarding.document'
    _description = 'Checklist giấy tờ tiếp nhận nhân viên'

    employee_id = fields.Many2one('hr.employee', string='Nhân viên', required=True, ondelete='cascade')
    company_id = fields.Many2one(related='employee_id.company_id', store=True)
    name = fields.Char(string='Tên giấy tờ', required=True)
    doc_type = fields.Selection([
        ('identity', 'Giấy tờ tùy thân (CCCD)'),
        ('degree', 'Bằng cấp / Chứng chỉ'),
        ('resume', 'Hồ sơ năng lực (Resume)'),
        ('health', 'Giấy khám sức khỏe'),
        ('other', 'Giấy tờ khác'),
    ], string='Loại tài liệu', default='other', required=True)
    is_required = fields.Boolean(string='Bắt buộc', default=True)
    is_submitted = fields.Boolean(string='Đã nộp', default=False)
    has_consent = fields.Boolean(string='Nhân viên đã đồng ý sử dụng (Consent)', default=False)
    attachment = fields.Binary(string='Tệp đính kèm', groups='hr.group_hr_user')
    attachment_filename = fields.Char(string='Tên tệp')

class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    lifecycle_state = fields.Selection([
        ('pending_onboarding', 'Chờ tiếp nhận'),
        ('active', 'Đang làm'),
        ('suspended', 'Tạm ngưng'),
        ('terminated', 'Đã nghỉ'),
    ], string='Trạng thái vòng đời', default='pending_onboarding', tracking=True)

    onboarding_review_state = fields.Selection([
        ('draft', 'Khởi tạo'),
        ('pending_docs', 'Thiếu hồ sơ - Chờ tiếp nhận'),
        ('submitted', 'Chờ duyệt tiếp nhận'),
        ('approved', 'Đã duyệt tiếp nhận'),
    ], string='Trạng thái duyệt tiếp nhận', default='draft', tracking=True)

    employment_start_date = fields.Date(string='Ngày bắt đầu làm việc', tracking=True)
    onboarding_doc_ids = fields.One2many('hr.onboarding.document', 'employee_id', string='Danh mục hồ sơ bắt buộc')
    is_docs_complete = fields.Boolean(string='Đủ hồ sơ bắt buộc', compute='_compute_is_docs_complete', store=True)

    account_handover_state = fields.Selection([
        ('not_started', 'Chưa bàn giao'),
        ('requested', 'Đã bàn giao cấp tài khoản'),
        ('provisioned', 'Đã cấp tài khoản'),
    ], string='Trạng thái cấp tài khoản', default='not_started', tracking=True)

    @api.depends('onboarding_doc_ids.is_required', 'onboarding_doc_ids.is_submitted')
    def _compute_is_docs_complete(self):
        for emp in self:
            req_docs = emp.onboarding_doc_ids.filtered(lambda d: d.is_required)
            emp.is_docs_complete = bool(req_docs) and all(d.is_submitted for d in req_docs)

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        default_items = [
            ('CCCD / Hộ chiếu', 'identity', True),
            ('Bằng cấp chuyên môn', 'degree', True),
            ('Giấy khám sức khỏe', 'health', True),
            ('CV / Resume ứng viên', 'resume', False),
        ]
        for emp in records:
            if not emp.onboarding_doc_ids:
                self.env['hr.onboarding.document'].create([
                    {
                        'employee_id': emp.id,
                        'name': name,
                        'doc_type': dtype,
                        'is_required': req,
                        'is_submitted': False,
                    }
                    for name, dtype, req in default_items
                ])
        return records

    def action_submit_onboarding(self):
        for emp in self:
            if emp.onboarding_review_state in ('submitted', 'approved') or emp.lifecycle_state == 'active':
                raise ValidationError(_("Hồ sơ tiếp nhận này đã được nộp hoặc kích hoạt, không tạo trùng lặp (HR-AC-01)."))
            if not emp.company_id or not emp.department_id or not emp.job_id or not emp.parent_id:
                raise ValidationError(_("Thiếu thông tin bắt buộc: Công ty, Phòng ban, Chức danh hoặc Quản lý trực tiếp."))
            if not emp.employment_start_date:
                raise ValidationError(_("Vui lòng nhập Ngày bắt đầu làm việc hợp lệ trước khi nộp."))
            if not emp.is_docs_complete:
                emp.onboarding_review_state = 'pending_docs'
                raise ValidationError(_("Thiếu hồ sơ bắt buộc theo danh mục. Hồ sơ được giữ ở trạng thái Chờ tiếp nhận."))
            emp.onboarding_review_state = 'submitted'

    def action_approve_onboarding(self):
        if not self.env.user.has_group('hr.group_hr_manager'):
            raise AccessError(_("Chỉ Quản lý / Người duyệt mới có quyền phê duyệt hồ sơ tiếp nhận."))
        for emp in self:
            if emp.onboarding_review_state != 'submitted':
                raise ValidationError(_("Hồ sơ phải ở trạng thái Chờ duyệt tiếp nhận trước khi phê duyệt."))
            if not emp.is_docs_complete:
                raise ValidationError(_("Không thể duyệt khi danh mục hồ sơ bắt buộc chưa hoàn tất."))
            emp.onboarding_review_state = 'approved'

    def action_activate_onboarding(self):
        if not self.env.user.has_group('hr.group_hr_manager'):
            raise AccessError(_("Chỉ Quản lý / Người duyệt mới có quyền kích hoạt nhân viên."))
        for emp in self:
            if emp.onboarding_review_state != 'approved':
                raise ValidationError(_("Hồ sơ phải được phê duyệt trước khi kích hoạt."))
            if emp.lifecycle_state == 'active':
                continue
            emp.lifecycle_state = 'active'
            emp.active = True
            emp.account_handover_state = 'provisioned' if emp.user_id else 'requested'
