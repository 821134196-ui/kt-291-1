from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import attendance_rule, clock_record, leave, salary_item, payroll, settlement, employee
from app.database import Base, engine

app = FastAPI(
    title="考勤与薪酬核算系统",
    description="中小企业HR考勤规则引擎、打卡与补卡、假勤额度、薪资项与算薪、薪资条、结算封存",
    version="1.0.0",
    redirect_slashes=False,
)


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(employee.router)
app.include_router(attendance_rule.router)
app.include_router(clock_record.router)
app.include_router(leave.router)
app.include_router(salary_item.router)
app.include_router(payroll.router)
app.include_router(settlement.router)


@app.get("/")
def root():
    return {"service": "考勤与薪酬核算系统", "version": "1.0.0"}


@app.get("/health")
def health():
    return {"status": "ok"}
