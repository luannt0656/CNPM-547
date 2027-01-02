from odoo.tests.common import TransactionCase

class TestProfileActivation(TransactionCase):
    def test_activate_and_handover(self):
        dept = self.env['hr.department'].create({'name': 'HR'})
        job = self.env['hr.job'].create({'name': 'Specialist'})
        emp = self.env['hr.employee'].create({'name': 'Test 20', 'department_id': dept.id, 'job_id': job.id, 'parent_id': self.env.ref('base.user_admin').employee_id.id, 'employment_start_date': '2027-01-06'})
        emp.onboarding_doc_ids.write({'is_submitted': True})
        emp.action_submit_onboarding()
        emp.action_approve_onboarding()
        emp.action_activate_onboarding()
        self.assertEqual(emp.lifecycle_state, 'active')
        self.assertEqual(emp.account_handover_state, 'requested')
