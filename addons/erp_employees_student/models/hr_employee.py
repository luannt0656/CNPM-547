from odoo import api, fields, models
from odoo.exceptions import ValidationError


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    hr_lifecycle_state = fields.Selection(
        [
            ("draft", "Onboarding Draft"),
            ("active", "Active"),
            ("transferred", "Transferred"),
            ("inactive", "Inactive"),
        ],
        string="Lifecycle State",
        default="draft",
        tracking=True,
    )
    onboarding_date = fields.Date(string="Onboarding Date", tracking=True)
    transfer_history_ids = fields.One2many(
        "hr.employee.transfer.history",
        "employee_id",
        string="Transfer History",
    )

    def action_complete_onboarding(self):
        history_model = self.env["hr.employee.transfer.history"]
        for employee in self:
            if employee.hr_lifecycle_state == "active" and employee.onboarding_date:
                continue
            if not employee.job_id or not employee.department_id:
                raise ValidationError(
                    "Vui lòng chọn đầy đủ Phòng ban và Chức danh trước khi hoàn tất Onboarding."
                )
            effective_date = employee.onboarding_date or fields.Date.context_today(self)
            employee.write({
                "onboarding_date": effective_date,
                "hr_lifecycle_state": "active",
            })
            history_model.create({
                "employee_id": employee.id,
                "change_type": "onboarding",
                "new_department_id": employee.department_id.id,
                "new_job_id": employee.job_id.id,
                "effective_date": effective_date,
                "note": "HR-MF-01: New hire onboarding completed",
            })

    def action_apply_transfer(
        self,
        new_department_id=None,
        new_job_id=None,
        effective_date=None,
        end_date=None,
        note=None,
    ):
        today = fields.Date.context_today(self)
        history_model = self.env["hr.employee.transfer.history"]
        for employee in self:
            target_dept_id = new_department_id or employee.department_id.id
            target_job_id = new_job_id or employee.job_id.id
            eff_date = effective_date or today

            if not target_dept_id or not target_job_id:
                raise ValidationError("Thiếu thông tin phòng ban hoặc chức danh điều chuyển.")
            if end_date and end_date < eff_date:
                raise ValidationError("Ngày kết thúc không được nhỏ hơn ngày hiệu lực.")

            old_dept_id = employee.department_id.id
            old_job_id = employee.job_id.id

            history_model.create({
                "employee_id": employee.id,
                "change_type": "transfer",
                "old_department_id": old_dept_id,
                "new_department_id": target_dept_id,
                "old_job_id": old_job_id,
                "new_job_id": target_job_id,
                "effective_date": eff_date,
                "end_date": end_date,
                "note": note or "HR-MF-02: Job transfer / modification",
            })

            if eff_date <= today:
                employee.write({
                    "department_id": target_dept_id,
                    "job_id": target_job_id,
                    "hr_lifecycle_state": "transferred",
                })


class HrEmployeeTransferHistory(models.Model):
    _name = "hr.employee.transfer.history"
    _description = "Employee Job Transfer History"
    _order = "effective_date desc, id desc"

    _sql_constraints = [
        (
            "check_effective_end_date",
            "CHECK(end_date IS NULL OR end_date >= effective_date)",
            "Ngày kết thúc không được nhỏ hơn ngày hiệu lực.",
        ),
    ]

    employee_id = fields.Many2one(
        "hr.employee",
        string="Employee",
        required=True,
        ondelete="cascade",
    )
    change_type = fields.Selection(
        [
            ("onboarding", "Onboarding"),
            ("transfer", "Transfer"),
        ],
        string="Change Type",
        required=True,
        default="transfer",
    )
    old_department_id = fields.Many2one("hr.department", string="Previous Department")
    new_department_id = fields.Many2one("hr.department", string="New Department", required=True)
    old_job_id = fields.Many2one("hr.job", string="Previous Job")
    new_job_id = fields.Many2one("hr.job", string="New Job", required=True)
    effective_date = fields.Date(string="Effective Date", required=True)
    end_date = fields.Date(string="End Date")
    note = fields.Char(string="Note")

    @api.constrains("employee_id", "effective_date", "end_date")
    def _check_date_overlap(self):
        for rec in self:
            if not rec.employee_id or not rec.effective_date:
                continue
            if rec.end_date and rec.end_date < rec.effective_date:
                raise ValidationError("Ngày kết thúc không được nhỏ hơn ngày hiệu lực.")

            domain = [
                ("id", "!=", rec.id),
                ("employee_id", "=", rec.employee_id.id),
                "|",
                ("end_date", "=", False),
                ("end_date", ">=", rec.effective_date),
            ]
            if rec.end_date:
                domain.append(("effective_date", "<=", rec.end_date))
            if self.search_count(domain):
                raise ValidationError(
                    "Khoảng thời gian hiệu lực bị trùng với một bản ghi lịch sử khác của nhân viên."
                )