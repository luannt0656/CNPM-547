import json
from psycopg2 import IntegrityError
from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests.common import TransactionCase


class TestHrMf07(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.emp = cls.env["hr.employee"].create({"name": "Test Employee MF07"})
        cls.sample_courses = json.dumps([
            {"course_ref": "CRS-01", "target_skills": ["python"], "prereqs": [], "reason": "gap"},
            {"course_ref": "CRS-02", "target_skills": ["sql"], "prereqs": ["CRS-01"], "reason": "gap"},
        ])

    def _create_run(self, key, state="done"):
        return self.env["erp.employees.ai.run"].create({
            "name": f"RUN-{key}",
            "employee_id": self.emp.id,
            "idempotency_key": key,
            "cutoff_at": fields.Datetime.now(),
            "source_version": "v1",
            "model_version": "m1",
            "input_snapshot": "{}",
            "state": state,
        })

    def test_01_to_05_happy_path_and_top5(self):
        run = self._create_run("k-happy-1")
        prop = self.env["erp.employees.ai.proposal"].create({
            "run_id": run.id,
            "confidence": 0.85,
            "recommendations_json": self.sample_courses,
        })
        self.assertEqual(len(prop._parse_top_courses()), 2)
        self.assertTrue(prop.action_accept_voluntary_plan())
        self.assertEqual(prop.state, "accepted")
        self.assertEqual(prop.accepted_by_id, self.env.user)

    def test_06_to_10_reject_and_lock(self):
        run = self._create_run("k-reject-1")
        prop = self.env["erp.employees.ai.proposal"].create({
            "run_id": run.id,
            "confidence": 0.72,
            "recommendations_json": self.sample_courses,
        })
        with self.assertRaises(UserError):
            prop.action_reject("   ")
        prop.action_reject("Not relevant now")
        self.assertEqual(prop.state, "rejected")
        with self.assertRaises(UserError):
            prop.action_accept_voluntary_plan()

    def test_11_to_15_idempotency_and_version_conflict(self):
        self._create_run("k-dup-1")
        with self.assertRaises(IntegrityError):
            with self.cr.savepoint():
                self._create_run("k-dup-1")

        run = self._create_run("k-ver-1")
        prop = self.env["erp.employees.ai.proposal"].create({
            "run_id": run.id,
            "confidence": 0.8,
            "recommendations_json": self.sample_courses,
        })
        with self.assertRaises(UserError):
            prop.action_accept_voluntary_plan(expected_version=99)

    def test_16_to_20_abstain_and_confidence_bounds(self):
        run = self._create_run("k-conf-1", state="abstained")
        with self.assertRaises(ValidationError):
            self.env["erp.employees.ai.proposal"].create({
                "run_id": run.id,
                "confidence": 1.5,
                "recommendations_json": "[]",
            })
        prop = self.env["erp.employees.ai.proposal"].create({
            "run_id": run.id,
            "confidence": 0.2,
            "state": "abstained",
            "recommendations_json": "[]",
        })
        with self.assertRaises(UserError):
            prop.action_accept_voluntary_plan()

    def test_21_to_25_expired_and_failed_run(self):
        run = self._create_run("k-exp-1")
        prop = self.env["erp.employees.ai.proposal"].create({
            "run_id": run.id,
            "confidence": 0.9,
            "recommendations_json": self.sample_courses,
        })
        run.action_mark_expired("consent_revoked")
        self.assertEqual(run.state, "expired")
        with self.assertRaises(UserError):
            prop.action_accept_voluntary_plan()

        failed_run = self._create_run("k-fail-1", state="failed")
        failed_run.write({"error_code": "MODEL_TIMEOUT"})
        self.assertEqual(failed_run.state, "failed")

    def test_26_to_30_top5_cap_and_no_contract_mutation(self):
        many = json.dumps([{"course_ref": f"C-{i}"} for i in range(8)])
        run = self._create_run("k-cap-1")
        prop = self.env["erp.employees.ai.proposal"].create({
            "run_id": run.id,
            "confidence": 0.77,
            "recommendations_json": many,
        })
        self.assertEqual(len(prop._parse_top_courses()), 5)
        before_name = self.emp.name
        prop.action_accept_voluntary_plan()
        self.assertEqual(self.emp.name, before_name)
