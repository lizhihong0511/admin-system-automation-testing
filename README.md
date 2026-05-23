# 后台管理系统 — 自动化测试作品集

[![Run Tests](https://github.com/lizhihong0511/admin-system-automation-testing/actions/workflows/test.yml/badge.svg)](https://github.com/lizhihong0511/admin-system-automation-testing/actions/workflows/test.yml)

一个完整的 **Web 后台管理系统** + **全链路自动化测试** 项目，用于展示软件测试工程能力。

## 项目概览

本项目包含两个部分：
- **被测应用**：基于 FastAPI 的后台管理系统（商品管理 + 用户管理 + RBAC 权限）
- **自动化测试**：API 测试 / 数据库校验 / Selenium UI 测试，三层全覆盖

## 技术栈

| 层级 | 技术 |
|------|------|
| 被测应用 | FastAPI + Jinja2 + SQLite |
| API 测试 | pytest + httpx |
| UI 测试 | Selenium WebDriver + pytest |
| 数据库测试 | pytest + sqlite3 直接校验 |
| 测试报告 | pytest-html (自动生成) |
| CI/CD | GitHub Actions |

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 启动应用（开发模式）
uvicorn app.main:app --reload --port 8000
# 浏览器打开 http://localhost:8000

# 3. 运行全部自动化测试
pytest

# 4. 仅运行 API 测试
pytest -m api

# 5. 仅运行数据库测试
pytest -m db

# 6. 仅运行 UI 测试（需要 Chrome 浏览器）
pytest -m ui

# 7. 查看测试报告
# 报告自动生成在 reports/test-report.html，浏览器直接打开
```

## 测试账号

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 管理员 | admin | admin123 |
| 普通用户 | testuser | test123 |

## 项目结构

```
project-4/
├── app/                        # 被测应用
│   ├── main.py                 # FastAPI 主应用（API + 页面路由）
│   ├── database.py             # 数据库初始化 & 种子数据
│   ├── auth.py                 # JWT 认证 & RBAC 权限
│   └── models.py               # Pydantic 请求/响应模型
├── templates/                  # Jinja2 页面模板
│   ├── login.html              # 登录页
│   ├── dashboard.html          # 仪表盘
│   ├── products.html           # 商品管理（CRUD + 弹窗）
│   └── users.html              # 用户管理（管理员专属）
├── tests/                      # 自动化测试
│   ├── conftest.py             # API 测试 fixtures（test DB + token）
│   ├── test_auth_api.py        # 认证接口测试（8 条）
│   ├── test_users_api.py       # 用户管理测试（14 条）
│   ├── test_products_api.py    # 商品管理测试（20 条）
│   ├── test_db_validation.py   # 数据库完整性校验（7 条）
│   └── test_ui/                # Selenium UI 测试
│       ├── conftest.py         # 浏览器 fixtures + 后台服务管理
│       ├── test_login.py       # 登录/导航/权限 UI 测试（7 条）
│       └── test_product_crud.py # 商品增删改查 UI 流程（6 条）
├── reports/                    # 测试报告输出目录
├── pytest.ini                  # pytest 配置（分组标记）
├── requirements.txt            # Python 依赖
└── .github/workflows/test.yml  # CI 自动测试
```

## 测试策略

### 测试分层

```
        ┌──────────┐
        │  UI 测试  │  6 条 — 覆盖完整用户操作流程
        ├──────────┤
        │  API 测试 │ 42 条 — 覆盖正常/异常/边界/权限
        ├──────────┤
        │  DB 校验  │  7 条 — 数据持久化 & 约束验证
        └──────────┘
```

### 测试设计思路

| 维度 | 覆盖内容 |
|------|----------|
| 功能测试 | 登录认证、用户 CRUD、商品 CRUD、搜索筛选 |
| 异常测试 | 密码错误、用户不存在、重复用户名、非法参数 |
| 边界测试 | 空值、最小值、最大值、负数、超长字符串 |
| 权限测试 | 未登录、普通用户越权操作管理员接口 |
| 数据校验 | API 操作后查数据库验证、CHECK 约束、唯一约束 |

### 测试标记分类

- `@pytest.mark.smoke` — 冒烟测试（核心流程 4 条）
- `@pytest.mark.api` — API 接口测试
- `@pytest.mark.db` — 数据库校验
- `@pytest.mark.ui` — Selenium UI 测试

运行指定分组：
```bash
pytest -m smoke      # 冒烟测试
pytest -m api        # API 测试
pytest -m "api or db"  # API + 数据库
```

## 测试报告

运行 `pytest` 后，HTML 报告自动生成在 `reports/test-report.html`：

- 通过/失败/跳过 统计
- 每个用例的执行时间
- 失败用例的完整 traceback

## CI/CD

每次 push 到 main 分支或创建 PR 时，GitHub Actions 自动运行全部 API + 数据库测试。

## License

MIT
