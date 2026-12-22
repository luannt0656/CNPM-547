import json
from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class ErpEmployeesAiProposal(models.Model):
    _name = "erp.employees.ai.proposal"
    _description = "HR-MF-07 Voluntary Development Proposal"
    _order = "create_date desc"

    run_id = fields.Many2one(
        "erp.employees.ai.run", required=True, ondelete="cascade", index=True
    )
    employee_id = fields.Many2one(
        related="run_id.employee_id", store=True, readonly=True
    )
    state = fields.Selection(
        [
            ("proposed", "Proposed"),
            ("abstained", "Abstained"),
            ("accepted", "Accepted"),
            ("rejected", "Rejected"),
            ("expired", "Expired"),
        ],
        default="proposed",
        required=True,
        index=True,
    )
    confidence = fields.Float(default=0.0)
    recommendations_json = fields.Text(
        default="[]",
        # Lưu danh sách tối đa 5 khóa: course_ref, target_skills, prereqs, reason
    )
    reject_reason = fields.Text()
    accepted_by_id = fields.Many2one("res.users", readonly=True)
    accepted_at = fields.Datetime(readonly=True)
    version_lock = fields.Integer(default=1, required=True)

    @api.constrains("confidence")
    def _check_confidence(self):
        for rec in self:
            if not (0.0 <= rec.confidence <= 1.0):
                raise ValidationError("Confidence must be between 0.0 and 1.0.")

    def _parse_top_courses(self):
        self.ensure_one()
        try:
            items = json.loads(self.recommendations_json or "[]")
        except ValueError as exc:
            raise UserError("Invalid proposal payload.") from exc
        if not isinstance(items, list):
            raise UserError("Proposal payload must be a list.")
        return items[:5]

    def action_accept_voluntary_plan(self, expected_version=None):
        for rec in self:
            if rec.run_id.state == "expired" or rec.state == "expired":
                raise UserError("Proposal expired due to source/permission change.")
            if rec.state == "accepted":
                continue
            if rec.state != "proposed":
                raise UserError("Only proposed items can be accepted.")
            if expected_version is not None and rec.version_lock != expected_version:
                raise UserError("Conflict: proposal was updated by another user.")

            courses = rec._parse_top_courses()
            if not courses:
                raise UserError("No valid course recommendations to accept.")

            # Ranh giới HR-MF-02: chỉ ghi nhận danh sách phát triển tự nguyện,
            # không tự sửa hợp đồng hay lịch làm việc.
            rec.write(
                {
                    "state": "accepted",
                    "accepted_by_id": self.env.user.id,
                    "accepted_at": fields.Datetime.now(),
                    "version_lock": rec.version_lock + 1,
                }
            )
        return True

    def action_reject(self, reason):
        reason = (reason or "").strip()
        if not reason:
            raise UserError("Rejection reason is required.")
        for rec in self:
            if rec.state == "accepted":
                raise UserError("Accepted proposal cannot be rejected.")
            rec.write({"state": "rejected", "reject_reason": reason})
        return True
