"""FastAPI 应用入口。"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import categories, items, agents, fetch, stats, auth, eval as eval_api

app = FastAPI(
    title="Data Middle Platform",
    description="个人多 Agent 分类数据平台后端（含用户/管理员角色权限 + 评测中台）",
    version="0.4.0",
)

# 允许前端跨域访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(categories.router, prefix="/api")
app.include_router(items.router, prefix="/api")
app.include_router(agents.router, prefix="/api")
app.include_router(fetch.router, prefix="/api")
app.include_router(stats.router, prefix="/api")
app.include_router(auth.router, prefix="/api")
app.include_router(eval_api.router, prefix="/api")


@app.get("/")
def root():
    return {"message": "Data Middle Platform API", "docs": "/docs"}
