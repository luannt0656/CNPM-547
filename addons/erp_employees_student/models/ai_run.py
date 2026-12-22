from odoo import fields, models


class ErpEmployeesAiRun(models.Model):
    _name = "erp.employees.ai.run"
    _description = "HR-AI-02 Training/Inference Run"
    _order = "create_date desc"

    name = fields.Char(required=True, copy=False)
    employee_id = fields.Many2one("hr.employee", required=True, index=True)
    idempotency_key = fields.Char(required=True, index=True)
    cutoff_at = fields.Datetime(required=True)
    source_version = fields.Char(required=True)
    model_version = fields.Char(required=True)
    input_snapshot = fields.Text(required=True)
    state = fields.Selection(
        [
            ("queued", "Queued"),
            ("running", "Running"),
            ("done", "Done"),
            ("abstained", "Abstained"),
            ("failed", "Failed"),
            ("expired", "Expired"),
        ],
        default="queued",
        required=True,
        index=True,
    )
    error_code = fields.Char()
    error_message = fields.Text()
    retry_count = fields.Integer(default=0)

    _sql_constraints = [
        (
            "uniq_hr_ai_02_idempotency",
            "unique(idempotency_key)",
            "Duplicate prediction request is not allowed.",
        )
    ]

    def action_mark_expired(self, reason="source_or_consent_changed"):
        # Chỉ đổi trạng thái job/đề xuất cũ, không đụng hồ sơ/hợp đồng gốc
        for rec in self:
            rec.write({"state": "expired", "error_code": reason})
