from copy import deepcopy
from sqlalchemy.orm import Session

from app.models import SalaryItem, EmployeeSalaryConfig
from app.utils.formula import FormulaEngine
from app.config import (
    SALARY_CATEGORY_BASE,
    SALARY_CATEGORY_ATTENDANCE_DEDUCTION,
)


class SalaryEngine:

    def calculate_employee_salary(self, employee_id: int, year_month: str, db: Session) -> dict:
        salary_items = (
            db.query(SalaryItem)
            .filter(SalaryItem.is_active == True)
            .order_by(SalaryItem.sort_order, SalaryItem.is_pretax.desc())
            .all()
        )

        employee_params = self._load_employee_params(employee_id, db)

        attendance_ctx = self._build_attendance_context(employee_id, year_month, db)

        context: dict = {}

        base_salary = 0.0
        for item_id, cfg in employee_params.items():
            if cfg.get("params"):
                bs = cfg["params"].get("base_salary")
                if bs is not None:
                    base_salary = float(bs)
                    break

        if base_salary == 0.0:
            for item in salary_items:
                if item.category == SALARY_CATEGORY_BASE:
                    cfg = employee_params.get(item.id, {})
                    if cfg.get("params"):
                        bs = cfg["params"].get("base_salary")
                        if bs is not None:
                            base_salary = float(bs)
                            break

        context["base_salary"] = base_salary

        hourly_rate = base_salary / 21.75 / 8 if base_salary > 0 else 0.0

        context["late_deduction"] = round(attendance_ctx.get("total_late_minutes", 0) * hourly_rate / 60, 2)
        context["early_deduction"] = round(attendance_ctx.get("total_early_minutes", 0) * hourly_rate / 60, 2)
        context["absent_deduction"] = round(attendance_ctx.get("absent_count", 0) * base_salary / 21.75, 2)
        context["overtime_hours"] = attendance_ctx.get("overtime_hours", 0.0)
        context["overtime_pay"] = 0.0
        context["leave_hours"] = attendance_ctx.get("leave_hours", 0.0)
        context["work_days"] = attendance_ctx.get("total_work_days", 0)

        for item_id, cfg in employee_params.items():
            if cfg.get("params"):
                for k, v in cfg["params"].items():
                    if k not in context:
                        context[k] = v

        engine = FormulaEngine()
        computed_items: list[dict] = []
        computed_map: dict[str, float] = {}

        def item_resolver(code: str) -> float:
            if code in computed_map:
                return computed_map[code]
            if code in context:
                return float(context[code])
            return 0.0

        engine.set_item_resolver(item_resolver)

        gross_pay = 0.0
        total_deduction = 0.0

        for salary_item in salary_items:
            cfg = employee_params.get(salary_item.id, {})
            formula_used = cfg.get("override_formula") or salary_item.formula

            if not formula_used:
                continue

            try:
                result, trace_info = engine.evaluate(formula_used, context)
            except Exception as e:
                result = 0.0
                trace_info = {
                    "formula_used": formula_used,
                    "error": str(e),
                }

            result = round(result, 2)
            context[salary_item.code] = result
            computed_map[salary_item.code] = result

            is_deduction = salary_item.category in (
                SALARY_CATEGORY_ATTENDANCE_DEDUCTION,
                "tax",
                "insurance",
            ) or result < 0

            if salary_item.is_pretax and not is_deduction:
                gross_pay += result
            if is_deduction or result < 0:
                total_deduction += abs(result)

            trace_info["formula_used"] = formula_used

            computed_items.append({
                "code": salary_item.code,
                "name": salary_item.name,
                "category": salary_item.category,
                "formula_used": formula_used,
                "amount": result,
                "is_pretax": salary_item.is_pretax,
                "trace": trace_info,
            })

        net_pay = round(gross_pay - total_deduction, 2)

        return {
            "items": computed_items,
            "gross_pay": round(gross_pay, 2),
            "total_deduction": round(total_deduction, 2),
            "net_pay": net_pay,
            "context_snapshot": deepcopy(context),
        }

    def _build_attendance_context(self, employee_id: int, year_month: str, db: Session) -> dict:
        from app.services.attendance_engine import AttendanceEngine

        attendance_engine = AttendanceEngine()
        summary = attendance_engine.get_monthly_summary(employee_id, year_month, db)

        records = attendance_engine.judge_month(employee_id, year_month, db)
        total_late_minutes = 0.0
        total_early_minutes = 0.0
        for r in records:
            total_late_minutes += r.late_minutes or 0.0
            total_early_minutes += r.early_minutes or 0.0

        return {
            "total_work_days": summary.get("total_work_days", 0),
            "late_count": summary.get("late_count", 0),
            "early_count": summary.get("early_count", 0),
            "absent_count": summary.get("absent_count", 0),
            "leave_hours": summary.get("leave_hours", 0.0),
            "overtime_hours": summary.get("overtime_hours", 0.0),
            "actual_work_hours": summary.get("actual_work_hours", 0.0),
            "total_late_minutes": round(total_late_minutes, 2),
            "total_early_minutes": round(total_early_minutes, 2),
        }

    def _load_employee_params(self, employee_id: int, db: Session) -> dict:
        configs = (
            db.query(EmployeeSalaryConfig)
            .filter(EmployeeSalaryConfig.employee_id == employee_id)
            .all()
        )

        result: dict[int, dict] = {}
        for cfg in configs:
            result[cfg.salary_item_id] = {
                "override_formula": cfg.override_formula,
                "params": cfg.params or {},
            }
        return result
