import base64
from datetime import date, datetime
from odoo.tests.common import TransactionCase
from odoo.exceptions import UserError


class TestHrWorkflows(TransactionCase):

    def setUp(self):
        super().setUp()
        self.user_emp = self.env['res.users'].create({
            'name': 'Nguyen Van A',
            'login': 'nv_a_test@example.com',
            'email': 'nv_a_test@example.com',
        })
        self.employee = self.env['hr.employee'].create({
            'name': 'Nguyen Van A',
            'user_id': self.user_emp.id,
        })
        self.receiver = self.env['hr.employee'].create({
            'name': 'Tran Thi B',
        })

    def test_contract_lock_and_renewal(self):
        v1 = self.env['hr.employee.version'].create({
            'version_name': 'HDLD Lan 1',
            'employee_id': self.employee.id,
            'effective_date': date(2026, 1, 1),
            'end_date': date(2026, 6, 30),
            'contract_terms': 'Dieu khoan hop dong goc',
            'signed_document': base64.b64encode(b'PDF_GOC'),
            'signed_filename': 'hd_goc.pdf',
            'is_both_signed': True,
            'change_reason': 'Ky moi hop dong',
        })
        v1.action_confirm_signed()
        self.assertTrue(v1.is_locked)

        with self.assertRaises(UserError):
            v1.write({'signed_document': base64.b64encode(b'PDF_MOI')})

        v2 = self.env['hr.employee.version'].create({
            'version_name': 'HDLD Gia Han 1',
            'employee_id': self.employee.id,
            'parent_version_id': v1.id,
            'effective_date': date(2026, 7, 1),
            'end_date': date(2026, 12, 31),
            'contract_terms': 'Dieu khoan gia han',
            'change_reason': 'Gia han hop dong 6 thang',
        })
        self.assertEqual(v2.parent_version_id, v1)

    def test_leave_approve_and_refuse_check(self):
        leave_type = self.env['hr.leave.type'].create({
            'name': 'Phep nam test',
            'leave_validation_type': 'hr',
        })
        allocation = self.env['hr.leave.allocation'].create({
            'name': 'Cap phat phep nam test',
            'employee_id': self.employee.id,
            'holiday_status_id': leave_type.id,
            'number_of_days': 10,
            'date_from': date(2026, 1, 1),
        })
        allocation.action_approve()
        if allocation.state != 'validate':
            allocation.action_validate()
        leave = self.env['hr.leave'].create({
            'name': 'Nghi phep ca nhan',
            'employee_id': self.employee.id,
            'holiday_status_id': leave_type.id,
            'request_date_from': date(2026, 12, 24),
            'request_date_to': date(2026, 12, 25),
            'date_from': datetime(2026, 12, 24, 8, 0, 0),
            'date_to': datetime(2026, 12, 25, 17, 0, 0),
            'decision_reason': 'Du ngay phep',
        })
        leave.action_approve()
        self.assertTrue(leave.is_unavailable_planning)

        with self.assertRaises(UserError):
            leave.action_refuse()

        leave.schedule_reconciled = True
        leave.action_refuse()
        self.assertFalse(leave.is_unavailable_planning)

    def test_offboarding_handover(self):
        sub = self.env['hr.employee'].create({
            'name': 'Le Van C',
            'parent_id': self.employee.id,
        })
        handover = self.env['hr.handover'].create({
            'name': 'Ban giao nghi viec Nguyen Van A',
            'employee_id': self.employee.id,
            'receiver_id': self.receiver.id,
            'handover_date': date(2026, 12, 31),
            'notes': 'Ban giao laptop va tai khoan he thong',
            'pending_notes': 'Chua ban giao the tu',
            'is_completed': False,
        })
        handover.action_start()
        self.assertEqual(handover.state, 'in_progress')

        with self.assertRaises(UserError):
            handover.action_done()

        handover.is_completed = True
        handover.action_done()

        self.assertEqual(sub.parent_id, self.receiver)
        self.assertFalse(self.user_emp.active)
        self.assertFalse(self.employee.active)
        self.assertEqual(handover.state, 'done')