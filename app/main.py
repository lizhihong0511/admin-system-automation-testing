import os
from fastapi import FastAPI, HTTPException, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.database import get_db, init_db, seed_db
from app.auth import hash_password, verify_password, create_token, decode_token, get_current_user, require_admin
from app.models import LoginRequest, UserCreate, UserUpdate, ProductCreate, ProductUpdate

app = FastAPI(title="后台管理系统 Demo", version="1.0.0")

templates = Jinja2Templates(directory="templates")

# ─── 启动时初始化数据库 ───────────────────────────────
@app.on_event("startup")
def on_startup():
    init_db()
    seed_db()


# ═══════════════════════════════════════════════════════
# PAGE 路由（返回 HTML 页面）
# ═══════════════════════════════════════════════════════

@app.get("/", response_class=HTMLResponse)
def page_login(request: Request):
    user = get_current_user(request)
    if user:
        return RedirectResponse("/dashboard", status_code=302)
    return templates.TemplateResponse("login.html", {"request": request})


@app.get("/dashboard", response_class=HTMLResponse)
def page_dashboard(request: Request):
    user = get_current_user(request)
    if not user:
        return RedirectResponse("/", status_code=302)
    conn = get_db()
    product_count = conn.execute("SELECT COUNT(*) as cnt FROM products").fetchone()["cnt"]
    user_count = conn.execute("SELECT COUNT(*) as cnt FROM users").fetchone()["cnt"]
    conn.close()
    return templates.TemplateResponse("dashboard.html", {
        "request": request, "user": user,
        "product_count": product_count, "user_count": user_count,
    })


@app.get("/products", response_class=HTMLResponse)
def page_products(request: Request):
    user = get_current_user(request)
    if not user:
        return RedirectResponse("/", status_code=302)
    conn = get_db()
    products = conn.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    conn.close()
    return templates.TemplateResponse("products.html", {
        "request": request, "user": user,
        "products": [dict(p) for p in products],
    })


@app.get("/users", response_class=HTMLResponse)
def page_users(request: Request):
    user = get_current_user(request)
    if not user or user.get("role") != "admin":
        return RedirectResponse("/dashboard", status_code=302)
    conn = get_db()
    users = conn.execute("SELECT id, username, role, email, status, created_at FROM users ORDER BY id").fetchall()
    conn.close()
    return templates.TemplateResponse("users.html", {
        "request": request, "user": user,
        "users": [dict(u) for u in users],
    })


# ═══════════════════════════════════════════════════════
# API 路由 — Auth
# ═══════════════════════════════════════════════════════

@app.post("/api/auth/login")
def api_login(data: LoginRequest):
    conn = get_db()
    row = conn.execute("SELECT * FROM users WHERE username = ?", (data.username,)).fetchone()
    conn.close()
    if not row or not verify_password(data.password, row["password_hash"]):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    if row["status"] != "active":
        raise HTTPException(status_code=403, detail="账号已被禁用")
    token = create_token(row["id"], row["username"], row["role"])
    return {"token": token, "username": row["username"], "role": row["role"]}


@app.get("/api/auth/me")
def api_me(request: Request):
    token = request.cookies.get("token")
    if not token:
        raise HTTPException(status_code=401, detail="未登录")
    payload = decode_token(token)
    return {"username": payload["username"], "role": payload["role"]}


# ═══════════════════════════════════════════════════════
# API 路由 — Users（admin only）
# ═══════════════════════════════════════════════════════

@app.get("/api/users")
def api_user_list(request: Request):
    require_admin(request)
    conn = get_db()
    rows = conn.execute("SELECT id, username, role, email, status, created_at FROM users ORDER BY id").fetchall()
    conn.close()
    return [dict(r) for r in rows]


@app.post("/api/users", status_code=201)
def api_user_create(data: UserCreate, request: Request):
    require_admin(request)
    conn = get_db()
    existing = conn.execute("SELECT id FROM users WHERE username = ?", (data.username,)).fetchone()
    if existing:
        conn.close()
        raise HTTPException(status_code=409, detail="用户名已存在")
    conn.execute(
        "INSERT INTO users (username, password_hash, role, email) VALUES (?, ?, ?, ?)",
        (data.username, hash_password(data.password), data.role, data.email),
    )
    conn.commit()
    user_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    row = conn.execute("SELECT id, username, role, email, status, created_at FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return dict(row)


@app.put("/api/users/{user_id}")
def api_user_update(user_id: int, data: UserUpdate, request: Request):
    require_admin(request)
    conn = get_db()
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="用户不存在")

    updates = {}
    if data.username is not None:
        updates["username"] = data.username
    if data.password is not None:
        updates["password_hash"] = hash_password(data.password)
    if data.role is not None:
        updates["role"] = data.role
    if data.email is not None:
        updates["email"] = data.email
    if data.status is not None:
        updates["status"] = data.status

    if updates:
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        conn.execute(f"UPDATE users SET {set_clause} WHERE id = ?", (*updates.values(), user_id))
        conn.commit()

    row = conn.execute("SELECT id, username, role, email, status, created_at FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return dict(row)


@app.delete("/api/users/{user_id}")
def api_user_delete(user_id: int, request: Request):
    payload = require_admin(request)
    if int(payload["sub"]) == user_id:
        raise HTTPException(status_code=400, detail="不能删除自己")
    conn = get_db()
    row = conn.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="用户不存在")
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()
    return {"detail": "删除成功"}


# ═══════════════════════════════════════════════════════
# API 路由 — Products
# ═══════════════════════════════════════════════════════

@app.get("/api/products")
def api_product_list(search: str = "", category: str = ""):
    conn = get_db()
    sql = "SELECT * FROM products WHERE 1=1"
    params = []
    if search:
        sql += " AND (name LIKE ? OR description LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])
    if category:
        sql += " AND category = ?"
        params.append(category)
    sql += " ORDER BY id DESC"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


@app.get("/api/products/{product_id}")
def api_product_detail(product_id: int):
    conn = get_db()
    row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="商品不存在")
    return dict(row)


@app.post("/api/products", status_code=201)
def api_product_create(data: ProductCreate, request: Request):
    require_admin(request)
    conn = get_db()
    conn.execute(
        "INSERT INTO products (name, category, price, stock, status, description) VALUES (?, ?, ?, ?, ?, ?)",
        (data.name, data.category, data.price, data.stock, data.status, data.description),
    )
    conn.commit()
    pid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    row = conn.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
    conn.close()
    return dict(row)


@app.put("/api/products/{product_id}")
def api_product_update(product_id: int, data: ProductUpdate, request: Request):
    require_admin(request)
    conn = get_db()
    row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="商品不存在")

    updates = {}
    for field in ["name", "category", "price", "stock", "status", "description"]:
        val = getattr(data, field, None)
        if val is not None:
            updates[field] = val

    if updates:
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        conn.execute(f"UPDATE products SET {set_clause} WHERE id = ?", (*updates.values(), product_id))
        conn.commit()

    row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    conn.close()
    return dict(row)


@app.delete("/api/products/{product_id}")
def api_product_delete(product_id: int, request: Request):
    require_admin(request)
    conn = get_db()
    row = conn.execute("SELECT id FROM products WHERE id = ?", (product_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="商品不存在")
    conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
    conn.commit()
    conn.close()
    return {"detail": "删除成功"}


# ═══════════════════════════════════════════════════════
# 页面登录/登出（表单提交）
# ═══════════════════════════════════════════════════════

@app.post("/login")
def handle_login(request: Request, username: str = Form(...), password: str = Form(...)):
    try:
        result = api_login(LoginRequest(username=username, password=password))
    except HTTPException as e:
        return templates.TemplateResponse("login.html", {
            "request": request, "error": e.detail,
        }, status_code=e.status_code)
    resp = RedirectResponse("/dashboard", status_code=302)
    resp.set_cookie(key="token", value=result["token"], httponly=True)
    return resp


@app.get("/logout")
def handle_logout():
    resp = RedirectResponse("/", status_code=302)
    resp.delete_cookie("token")
    return resp
