# HR-AI-02 Training & Evaluation

Chạy từ thư mục `addons/erp_employees_student/ai_hr_ai_02`:

```bash
python3 train.py --train-data data/train.json --out-dir artifacts/run_42 --seed 42
python3 evaluate.py --train-data data/train.json --eval-data data/test.json --checkpoint artifacts/run_42/checkpoint.json
