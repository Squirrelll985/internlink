from __future__ import annotations

import csv
import io
import os
import secrets
import sqlite3
from datetime import datetime, timedelta
from functools import wraps
from pathlib import Path

from flask import (
    Flask, Response, abort, flash, g, redirect, render_template, request,
    send_from_directory, session, url_for
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"
DATABASE = INSTANCE_DIR / "internlink.db"
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
ALLOWED_IMAGE_EXT = {"png", "jpg", "jpeg", "webp", "gif"}
ALLOWED_RESUME_EXT = {"pdf", "doc", "docx"}

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
    MAX_CONTENT_LENGTH=8 * 1024 * 1024,
)


def get_db():
    if "db" not in g:
        INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db


@app.teardown_appcontext
def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query_all(sql, params=()):
    return get_db().execute(sql, params).fetchall()


def query_one(sql, params=()):
    return get_db().execute(sql, params).fetchone()


def execute(sql, params=()):
    db = get_db()
    cur = db.execute(sql, params)
    db.commit()
    return cur


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def date_str(dt: datetime):
    return dt.strftime("%Y-%m-%d")


def allowed_file(filename: str, allowed: set[str]):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed


def save_upload(file_obj, subdir: str, allowed: set[str]):
    if not file_obj or not file_obj.filename:
        return None
    if not allowed_file(file_obj.filename, allowed):
        raise ValueError("文件格式不支持")
    ext = file_obj.filename.rsplit(".", 1)[1].lower()
    stem = secure_filename(Path(file_obj.filename).stem) or "upload"
    filename = f"{stem}_{datetime.now().strftime('%Y%m%d%H%M%S%f')}.{ext}"
    target = UPLOAD_DIR / subdir
    target.mkdir(parents=True, exist_ok=True)
    file_obj.save(target / filename)
    return f"uploads/{subdir}/{filename}"


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("请先登录后再访问该功能。", "warning")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        if session.get("role") != "admin":
            abort(403)
        return view(*args, **kwargs)
    return wrapped


PHOTO_DIR = "images/photos"
JOB_PHOTOS = {
    f"images/jobs/{kind}.svg": f"{PHOTO_DIR}/job-{kind}.webp"
    for kind in ("business", "consulting", "data", "default", "finance", "frontend", "media", "product", "supply")
}
AVATAR_PHOTOS = {
    f"images/avatar-{name}.svg": f"{PHOTO_DIR}/avatar-{name}.webp"
    for name in ("admin", "student", "chen", "li")
}
COMPANY_PHOTOS = {
    "images/logos/xinghai.svg": JOB_PHOTOS["images/jobs/frontend.svg"],
    "images/logos/yunshan.svg": JOB_PHOTOS["images/jobs/data.svg"],
    "images/logos/chengming.svg": JOB_PHOTOS["images/jobs/consulting.svg"],
    "images/logos/qinghe.svg": JOB_PHOTOS["images/jobs/media.svg"],
    "images/logos/yuanhang.svg": JOB_PHOTOS["images/jobs/supply.svg"],
    "images/logos/jiguang.svg": JOB_PHOTOS["images/jobs/finance.svg"],
}


@app.template_filter()
def job_photo(path):
    return JOB_PHOTOS.get(path, path) or JOB_PHOTOS["images/jobs/default.svg"]


@app.template_filter()
def avatar_photo(path):
    return AVATAR_PHOTOS.get(path, path) or "images/avatar-default.svg"


@app.template_filter()
def company_photo(logo):
    return COMPANY_PHOTOS.get(logo, JOB_PHOTOS["images/jobs/default.svg"])


@app.context_processor
def inject_globals():
    return {"now": datetime.now().strftime("%m/%d %a %H:%M")}


@app.before_request
def load_logged_in_user():
    g.user = None
    if session.get("user_id"):
        g.user = query_one("SELECT * FROM users WHERE id=?", (session["user_id"],))


def log_action(action: str, detail: str = ""):
    if session.get("user_id"):
        execute(
            "INSERT INTO operation_logs(user_id, action, detail, created_at) VALUES(?,?,?,?)",
            (session["user_id"], action, detail, now_str()),
        )


def init_db():
    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript((BASE_DIR / "schema.sql").read_text(encoding="utf-8"))

    exists = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if exists:
        db.close()
        return

    now = datetime.now()
    users = [
        ("admin", generate_password_hash("admin123"), "系统管理员", "admin", "管理学院", "admin@internlink.local", "", "20230001", "images/avatar-admin.svg", "数字化就业服务中心", now_str()),
        ("student", generate_password_hash("student123"), "林嘉禾", "student", "管理学院", "student@internlink.local", "", "20230088", "images/avatar-student.svg", "市场营销 · 求职方向：产品/运营", now_str()),
        ("chenyu", generate_password_hash("123456"), "陈宇", "student", "计算机学院", "chenyu@example.com", "", "20230116", "images/avatar-chen.svg", "软件工程 · 求职方向：前端开发", now_str()),
        ("liqing", generate_password_hash("123456"), "李晴", "student", "经济学院", "liqing@example.com", "", "20230209", "images/avatar-li.svg", "金融学 · 求职方向：数据分析", now_str()),
    ]
    db.executemany(
        "INSERT INTO users(username,password,name,role,college,email,phone,student_no,avatar,bio,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        users,
    )

    companies = [
        ("星海科技", "互联网/软件", "深圳", "500-999人", "images/logos/xinghai.svg", "聚焦企业数字化与智能协作平台，重视年轻人才成长与技术创新。", "A轮", now_str()),
        ("云杉数据", "大数据/人工智能", "武汉", "100-499人", "images/logos/yunshan.svg", "面向零售与制造行业提供数据中台、商业智能和AI分析产品。", "B轮", now_str()),
        ("澄明咨询", "咨询/专业服务", "上海", "100-499人", "images/logos/chengming.svg", "提供战略、运营与数字化转型咨询服务，强调结构化思维与项目实践。", "成熟期", now_str()),
        ("青禾文创", "文化传媒", "杭州", "50-99人", "images/logos/qinghe.svg", "专注青年文化内容、品牌传播与新媒体运营，拥有多个校园内容IP。", "成长型", now_str()),
        ("远航供应链", "物流/供应链", "广州", "1000-9999人", "images/logos/yuanhang.svg", "全国性供应链服务企业，业务覆盖仓储、运输、采购和数字物流。", "上市公司", now_str()),
        ("极光金融科技", "金融科技", "北京", "500-999人", "images/logos/jiguang.svg", "为金融机构提供风控、数据与客户运营技术解决方案。", "C轮", now_str()),
    ]
    db.executemany(
        "INSERT INTO companies(name,industry,city,size,logo,description,stage,created_at) VALUES(?,?,?,?,?,?,?,?)",
        companies,
    )

    company_ids = {r["name"]: r["id"] for r in db.execute("SELECT id,name FROM companies")}
    jobs = [
        (company_ids["星海科技"], "产品运营实习生", "产品/运营", "深圳", "150-200/天", "本科", "3个月", "每周4天", "images/jobs/product.svg", "协助产品上线、用户反馈整理、运营数据复盘与活动策划。", "数据敏感、沟通协作、Excel/SQL基础", 8, date_str(now + timedelta(days=28)), "招聘中", 1),
        (company_ids["云杉数据"], "数据分析实习生", "数据分析", "武汉", "160-220/天", "本科", "4个月", "每周4天", "images/jobs/data.svg", "参与业务指标体系梳理、数据清洗、可视化看板与专题分析。", "SQL、Python、统计分析、Power BI", 6, date_str(now + timedelta(days=25)), "招聘中", 1),
        (company_ids["澄明咨询"], "咨询项目助理", "咨询", "上海", "180-250/天", "本科", "3个月", "每周5天", "images/jobs/consulting.svg", "协助行业研究、访谈纪要、数据整理和项目材料制作。", "逻辑清晰、PPT、Excel、英文阅读", 5, date_str(now + timedelta(days=20)), "招聘中", 1),
        (company_ids["青禾文创"], "新媒体运营实习生", "市场/传媒", "杭州", "120-180/天", "本科", "3个月", "每周4天", "images/jobs/media.svg", "参与公众号/小红书内容策划、热点选题、数据复盘与活动执行。", "文案能力、审美、短视频基础", 10, date_str(now + timedelta(days=30)), "招聘中", 1),
        (company_ids["远航供应链"], "供应链计划实习生", "供应链", "广州", "150-200/天", "本科", "4个月", "每周5天", "images/jobs/supply.svg", "协助订单计划、库存分析、异常跟踪与供应链数据维护。", "Excel、数据意识、责任心", 7, date_str(now + timedelta(days=18)), "招聘中", 1),
        (company_ids["极光金融科技"], "风控策略实习生", "金融/风控", "北京", "200-260/天", "硕士优先", "3个月", "每周4天", "images/jobs/finance.svg", "参与风险指标监控、策略效果评估和规则配置支持。", "Python/SQL、金融基础、逻辑分析", 4, date_str(now + timedelta(days=22)), "招聘中", 1),
        (company_ids["星海科技"], "前端开发实习生", "研发", "深圳", "200-280/天", "本科", "4个月", "每周4天", "images/jobs/frontend.svg", "参与管理后台与移动端Web页面开发、组件维护及性能优化。", "HTML/CSS/JavaScript、Vue/React", 5, date_str(now + timedelta(days=27)), "招聘中", 1),
        (company_ids["云杉数据"], "商业分析助理", "商业分析", "武汉", "150-210/天", "本科", "3个月", "每周4天", "images/jobs/business.svg", "围绕客户增长、渠道效率和产品转化开展数据分析与周报输出。", "Excel、SQL、商业敏感度", 6, date_str(now + timedelta(days=16)), "招聘中", 1),
    ]
    db.executemany(
        """INSERT INTO jobs(company_id,title,category,city,salary,education,duration,workdays,cover,description,requirements,quota,deadline,status,featured)
           VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        jobs,
    )

    job_ids = {r["title"]: r["id"] for r in db.execute("SELECT id,title FROM jobs")}
    app_rows = [
        (2, job_ids["产品运营实习生"], "已投递", "对产品运营与校园用户增长有实践经验，希望参与真实业务。", "", now_str(), now_str()),
        (2, job_ids["数据分析实习生"], "面试中", "完成过课程数据分析项目，熟悉SQL与可视化。", "", (now - timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S"), now_str()),
        (3, job_ids["前端开发实习生"], "已录用", "熟悉React与响应式前端开发。", "", (now - timedelta(days=8)).strftime("%Y-%m-%d %H:%M:%S"), now_str()),
        (4, job_ids["商业分析助理"], "已投递", "关注商业分析与增长策略，具备金融数据处理基础。", "", (now - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S"), now_str()),
        (4, job_ids["风控策略实习生"], "已拒绝", "具备计量经济学基础。", "", (now - timedelta(days=9)).strftime("%Y-%m-%d %H:%M:%S"), now_str()),
    ]
    db.executemany(
        "INSERT INTO applications(user_id,job_id,status,self_intro,resume_path,applied_at,updated_at) VALUES(?,?,?,?,?,?,?)",
        app_rows,
    )
    db.executemany(
        "INSERT INTO favorites(user_id,job_id,created_at) VALUES(?,?,?)",
        [(2, job_ids["新媒体运营实习生"], now_str()), (2, job_ids["商业分析助理"], now_str()), (3, job_ids["数据分析实习生"], now_str())],
    )
    app2 = db.execute("SELECT id FROM applications WHERE user_id=2 AND status='面试中'").fetchone()[0]
    db.execute(
        "INSERT INTO interviews(application_id,interview_time,method,location,contact,note,status,created_at) VALUES(?,?,?,?,?,?,?,?)",
        (app2, (now + timedelta(days=3)).strftime("%Y-%m-%d 14:30"), "线上面试", "腾讯会议 628-441-209", "招聘经理 王老师", "准备项目案例与数据分析思路。", "待参加", now_str()),
    )
    db.executemany(
        "INSERT INTO notices(title,content,level,published_at) VALUES(?,?,?,?)",
        [
            ("秋季实习岗位集中上线", "本周新增互联网、数据分析、咨询与供应链方向岗位，请同学们及时完善个人信息并关注截止日期。", "重要", now_str()),
            ("求职材料规范提醒", "上传简历前请检查联系方式、教育经历和项目经历，文件建议使用PDF格式。", "普通", (now - timedelta(days=3)).strftime("%Y-%m-%d %H:%M:%S")),
            ("模拟面试活动报名", "就业服务中心将于下周开展模拟面试与简历门诊，具体安排请关注学院通知。", "活动", (now - timedelta(days=5)).strftime("%Y-%m-%d %H:%M:%S")),
        ],
    )
    db.commit()
    db.close()


@app.route("/")
def index():
    return redirect(url_for("dashboard") if session.get("user_id") else url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = query_one("SELECT * FROM users WHERE username=?", (username,))
        if not user or not check_password_hash(user["password"], password):
            flash("账号或密码不正确，请重新输入。", "danger")
        else:
            session.clear()
            session["user_id"] = user["id"]
            session["role"] = user["role"]
            log_action("用户登录", f"账号 {username} 登录系统")
            flash(f"欢迎回来，{user['name']}。", "success")
            return redirect(request.args.get("next") or url_for("dashboard"))
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        name = request.form.get("name", "").strip()
        password = request.form.get("password", "")
        college = request.form.get("college", "").strip()
        email = request.form.get("email", "").strip()
        if len(username) < 3 or len(password) < 6 or not name:
            flash("请完整填写信息，账号不少于3位，密码不少于6位。", "warning")
        elif query_one("SELECT id FROM users WHERE username=?", (username,)):
            flash("该账号已存在。", "danger")
        else:
            execute(
                "INSERT INTO users(username,password,name,role,college,email,phone,student_no,avatar,bio,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (username, generate_password_hash(password), name, "student", college, email, "", "", "images/avatar-default.svg", "", now_str()),
            )
            flash("注册成功，请使用新账号登录。", "success")
            return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/logout")
def logout():
    if session.get("user_id"):
        log_action("退出登录", "用户主动退出系统")
    session.clear()
    flash("已安全退出。", "info")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    stats = {
        "jobs": query_one("SELECT COUNT(*) c FROM jobs WHERE status='招聘中'")["c"],
        "companies": query_one("SELECT COUNT(*) c FROM companies")["c"],
        "applications": query_one("SELECT COUNT(*) c FROM applications")["c"],
        "interviews": query_one("SELECT COUNT(*) c FROM interviews")["c"],
    }
    featured = query_all(
        """SELECT j.*, c.name company_name, c.logo company_logo
           FROM jobs j JOIN companies c ON j.company_id=c.id
           WHERE j.status='招聘中' ORDER BY j.featured DESC, j.id DESC LIMIT 4"""
    )
    notices = query_all("SELECT * FROM notices ORDER BY id DESC LIMIT 4")

    my_stats = None
    my_apps = []
    if session.get("role") == "student":
        uid = session["user_id"]
        my_stats = {
            "applied": query_one("SELECT COUNT(*) c FROM applications WHERE user_id=?", (uid,))["c"],
            "interview": query_one("SELECT COUNT(*) c FROM applications WHERE user_id=? AND status='面试中'", (uid,))["c"],
            "offer": query_one("SELECT COUNT(*) c FROM applications WHERE user_id=? AND status='已录用'", (uid,))["c"],
            "favorite": query_one("SELECT COUNT(*) c FROM favorites WHERE user_id=?", (uid,))["c"],
        }
        my_apps = query_all(
            """SELECT a.*, j.title, c.name company_name FROM applications a
               JOIN jobs j ON a.job_id=j.id JOIN companies c ON j.company_id=c.id
               WHERE a.user_id=? ORDER BY a.updated_at DESC LIMIT 5""",
            (uid,),
        )
    else:
        my_apps = query_all(
            """SELECT a.*, u.name student_name, j.title, c.name company_name FROM applications a
               JOIN users u ON a.user_id=u.id JOIN jobs j ON a.job_id=j.id JOIN companies c ON j.company_id=c.id
               ORDER BY a.updated_at DESC LIMIT 6"""
        )

    return render_template("dashboard.html", stats=stats, my_stats=my_stats, featured=featured, notices=notices, my_apps=my_apps)


@app.route("/jobs")
@login_required
def jobs():
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    city = request.args.get("city", "").strip()
    status = request.args.get("status", "招聘中").strip()
    sql = """SELECT j.*, c.name company_name, c.industry, c.logo company_logo,
                    (SELECT COUNT(*) FROM applications a WHERE a.job_id=j.id) apply_count
             FROM jobs j JOIN companies c ON j.company_id=c.id WHERE 1=1"""
    params = []
    if q:
        sql += " AND (j.title LIKE ? OR c.name LIKE ? OR j.description LIKE ?)"
        like = f"%{q}%"
        params += [like, like, like]
    if category:
        sql += " AND j.category=?"; params.append(category)
    if city:
        sql += " AND j.city=?"; params.append(city)
    if status:
        sql += " AND j.status=?"; params.append(status)
    sql += " ORDER BY j.featured DESC, j.id DESC"
    rows = query_all(sql, params)
    categories = [r["category"] for r in query_all("SELECT DISTINCT category FROM jobs ORDER BY category")]
    cities = [r["city"] for r in query_all("SELECT DISTINCT city FROM jobs ORDER BY city")]
    favorite_ids = set()
    applied_ids = set()
    if session.get("role") == "student":
        favorite_ids = {r["job_id"] for r in query_all("SELECT job_id FROM favorites WHERE user_id=?", (session["user_id"],))}
        applied_ids = {r["job_id"] for r in query_all("SELECT job_id FROM applications WHERE user_id=?", (session["user_id"],))}
    return render_template("jobs.html", jobs=rows, categories=categories, cities=cities, favorite_ids=favorite_ids, applied_ids=applied_ids)


@app.route("/jobs/<int:job_id>")
@login_required
def job_detail(job_id):
    job = query_one(
        """SELECT j.*, c.name company_name, c.industry, c.logo company_logo, c.description company_description,
                  c.size company_size, c.stage company_stage
           FROM jobs j JOIN companies c ON j.company_id=c.id WHERE j.id=?""",
        (job_id,),
    )
    if not job:
        abort(404)
    applied = favorite = False
    app_row = None
    if session.get("role") == "student":
        app_row = query_one("SELECT * FROM applications WHERE user_id=? AND job_id=?", (session["user_id"], job_id))
        applied = bool(app_row)
        favorite = bool(query_one("SELECT id FROM favorites WHERE user_id=? AND job_id=?", (session["user_id"], job_id)))
    similar = query_all(
        """SELECT j.*, c.name company_name FROM jobs j JOIN companies c ON j.company_id=c.id
           WHERE j.category=? AND j.id<>? AND j.status='招聘中' LIMIT 3""",
        (job["category"], job_id),
    )
    return render_template("job_detail.html", job=job, applied=applied, favorite=favorite, application=app_row, similar=similar)


@app.post("/jobs/<int:job_id>/favorite")
@login_required
def toggle_favorite(job_id):
    if session.get("role") != "student": abort(403)
    exists = query_one("SELECT id FROM favorites WHERE user_id=? AND job_id=?", (session["user_id"], job_id))
    if exists:
        execute("DELETE FROM favorites WHERE id=?", (exists["id"],))
        flash("已取消收藏。", "info")
    else:
        execute("INSERT INTO favorites(user_id,job_id,created_at) VALUES(?,?,?)", (session["user_id"], job_id, now_str()))
        flash("岗位已加入收藏。", "success")
    return redirect(request.referrer or url_for("jobs"))


@app.route("/jobs/<int:job_id>/apply", methods=["GET", "POST"])
@login_required
def apply_job(job_id):
    if session.get("role") != "student": abort(403)
    job = query_one("SELECT j.*, c.name company_name FROM jobs j JOIN companies c ON j.company_id=c.id WHERE j.id=?", (job_id,))
    if not job: abort(404)
    if query_one("SELECT id FROM applications WHERE user_id=? AND job_id=?", (session["user_id"], job_id)):
        flash("你已经投递过该岗位。", "warning")
        return redirect(url_for("job_detail", job_id=job_id))
    if request.method == "POST":
        self_intro = request.form.get("self_intro", "").strip()
        resume_path = ""
        try:
            resume_path = save_upload(request.files.get("resume"), "resumes", ALLOWED_RESUME_EXT) or ""
        except ValueError:
            flash("简历仅支持 PDF/DOC/DOCX 格式。", "danger")
            return render_template("apply_job.html", job=job)
        execute(
            "INSERT INTO applications(user_id,job_id,status,self_intro,resume_path,applied_at,updated_at) VALUES(?,?,?,?,?,?,?)",
            (session["user_id"], job_id, "已投递", self_intro, resume_path, now_str(), now_str()),
        )
        log_action("投递岗位", f"投递岗位：{job['title']}")
        flash("投递成功，申请已进入企业筛选流程。", "success")
        return redirect(url_for("my_applications"))
    return render_template("apply_job.html", job=job)


@app.route("/applications")
@login_required
def my_applications():
    if session.get("role") == "admin":
        return redirect(url_for("admin_applications"))
    rows = query_all(
        """SELECT a.*, j.title, j.city, j.salary, j.cover, c.name company_name, c.logo company_logo,
                  i.interview_time, i.method, i.status interview_status
           FROM applications a JOIN jobs j ON a.job_id=j.id JOIN companies c ON j.company_id=c.id
           LEFT JOIN interviews i ON i.application_id=a.id
           WHERE a.user_id=? ORDER BY a.updated_at DESC""",
        (session["user_id"],),
    )
    counts = {s: query_one("SELECT COUNT(*) c FROM applications WHERE user_id=? AND status=?", (session["user_id"], s))["c"] for s in ["已投递","面试中","已录用","已拒绝"]}
    return render_template("applications.html", applications=rows, counts=counts)


@app.post("/applications/<int:app_id>/withdraw")
@login_required
def withdraw_application(app_id):
    row = query_one("SELECT * FROM applications WHERE id=? AND user_id=?", (app_id, session["user_id"]))
    if not row: abort(404)
    if row["status"] not in ("已投递",):
        flash("当前状态不允许撤回。", "warning")
    else:
        execute("UPDATE applications SET status='已撤回', updated_at=? WHERE id=?", (now_str(), app_id))
        log_action("撤回申请", f"申请ID {app_id}")
        flash("申请已撤回。", "info")
    return redirect(url_for("my_applications"))


@app.route("/favorites")
@login_required
def favorites():
    if session.get("role") != "student": abort(403)
    rows = query_all(
        """SELECT f.id favorite_id, j.*, c.name company_name, c.logo company_logo
           FROM favorites f JOIN jobs j ON f.job_id=j.id JOIN companies c ON j.company_id=c.id
           WHERE f.user_id=? ORDER BY f.id DESC""",
        (session["user_id"],),
    )
    return render_template("favorites.html", jobs=rows)


@app.route("/companies")
@login_required
def companies():
    rows = query_all(
        """SELECT c.*, (SELECT COUNT(*) FROM jobs j WHERE j.company_id=c.id AND j.status='招聘中') open_jobs
           FROM companies c ORDER BY c.id DESC"""
    )
    return render_template("companies.html", companies=rows)


@app.route("/notices")
@login_required
def notices():
    return render_template("notices.html", notices=query_all("SELECT * FROM notices ORDER BY id DESC"))


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        college = request.form.get("college", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        student_no = request.form.get("student_no", "").strip()
        bio = request.form.get("bio", "").strip()
        avatar = g.user["avatar"]
        try:
            avatar = save_upload(request.files.get("avatar"), "avatars", ALLOWED_IMAGE_EXT) or avatar
        except ValueError:
            flash("头像仅支持常见图片格式。", "danger")
            return redirect(url_for("profile"))
        execute("UPDATE users SET name=?,college=?,email=?,phone=?,student_no=?,bio=?,avatar=? WHERE id=?",
                (name,college,email,phone,student_no,bio,avatar,session["user_id"]))
        log_action("更新个人资料", "修改个人资料或头像")
        flash("个人资料已保存。", "success")
        return redirect(url_for("profile"))
    return render_template("profile.html")


@app.post("/profile/password")
@login_required
def change_password():
    old = request.form.get("old_password", "")
    new = request.form.get("new_password", "")
    if not check_password_hash(g.user["password"], old):
        flash("原密码不正确。", "danger")
    elif len(new) < 6:
        flash("新密码至少需要6位。", "warning")
    else:
        execute("UPDATE users SET password=? WHERE id=?", (generate_password_hash(new), session["user_id"]))
        log_action("修改密码", "用户修改登录密码")
        flash("密码修改成功。", "success")
    return redirect(url_for("profile"))


@app.route("/admin/jobs")
@admin_required
def admin_jobs():
    rows = query_all(
        """SELECT j.*, c.name company_name, (SELECT COUNT(*) FROM applications a WHERE a.job_id=j.id) apply_count
           FROM jobs j JOIN companies c ON j.company_id=c.id ORDER BY j.id DESC"""
    )
    return render_template("admin_jobs.html", jobs=rows)


@app.route("/admin/jobs/new", methods=["GET", "POST"])
@admin_required
def admin_job_new():
    companies_rows = query_all("SELECT * FROM companies ORDER BY name")
    if request.method == "POST":
        try:
            cover = save_upload(request.files.get("cover"), "jobs", ALLOWED_IMAGE_EXT) or "images/jobs/default.svg"
        except ValueError:
            flash("岗位封面仅支持常见图片格式。", "danger")
            return render_template("admin_job_form.html", companies=companies_rows, job=None)
        vals = [
            request.form.get("company_id"), request.form.get("title"), request.form.get("category"), request.form.get("city"),
            request.form.get("salary"), request.form.get("education"), request.form.get("duration"), request.form.get("workdays"),
            cover, request.form.get("description"), request.form.get("requirements"), int(request.form.get("quota") or 1),
            request.form.get("deadline"), request.form.get("status") or "招聘中", 1 if request.form.get("featured") else 0,
        ]
        execute("""INSERT INTO jobs(company_id,title,category,city,salary,education,duration,workdays,cover,description,requirements,quota,deadline,status,featured)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", vals)
        log_action("新增岗位", request.form.get("title", ""))
        flash("岗位已发布。", "success")
        return redirect(url_for("admin_jobs"))
    return render_template("admin_job_form.html", companies=companies_rows, job=None)


@app.route("/admin/jobs/<int:job_id>/edit", methods=["GET", "POST"])
@admin_required
def admin_job_edit(job_id):
    job = query_one("SELECT * FROM jobs WHERE id=?", (job_id,))
    if not job: abort(404)
    companies_rows = query_all("SELECT * FROM companies ORDER BY name")
    if request.method == "POST":
        cover = job["cover"]
        try:
            cover = save_upload(request.files.get("cover"), "jobs", ALLOWED_IMAGE_EXT) or cover
        except ValueError:
            flash("岗位封面仅支持常见图片格式。", "danger")
            return redirect(url_for("admin_job_edit", job_id=job_id))
        vals = [
            request.form.get("company_id"), request.form.get("title"), request.form.get("category"), request.form.get("city"),
            request.form.get("salary"), request.form.get("education"), request.form.get("duration"), request.form.get("workdays"),
            cover, request.form.get("description"), request.form.get("requirements"), int(request.form.get("quota") or 1),
            request.form.get("deadline"), request.form.get("status") or "招聘中", 1 if request.form.get("featured") else 0, job_id,
        ]
        execute("""UPDATE jobs SET company_id=?,title=?,category=?,city=?,salary=?,education=?,duration=?,workdays=?,cover=?,description=?,requirements=?,quota=?,deadline=?,status=?,featured=? WHERE id=?""", vals)
        log_action("编辑岗位", f"岗位ID {job_id}")
        flash("岗位信息已更新。", "success")
        return redirect(url_for("admin_jobs"))
    return render_template("admin_job_form.html", companies=companies_rows, job=job)


@app.post("/admin/jobs/<int:job_id>/toggle")
@admin_required
def admin_job_toggle(job_id):
    row = query_one("SELECT status,title FROM jobs WHERE id=?", (job_id,))
    if not row: abort(404)
    new_status = "已关闭" if row["status"] == "招聘中" else "招聘中"
    execute("UPDATE jobs SET status=? WHERE id=?", (new_status, job_id))
    log_action("切换岗位状态", f"{row['title']} -> {new_status}")
    flash(f"岗位状态已更新为“{new_status}”。", "success")
    return redirect(url_for("admin_jobs"))


@app.route("/admin/applications")
@admin_required
def admin_applications():
    status = request.args.get("status", "")
    q = request.args.get("q", "").strip()
    sql = """SELECT a.*, u.name student_name, u.student_no, u.college, u.avatar, j.title, c.name company_name
             FROM applications a JOIN users u ON a.user_id=u.id JOIN jobs j ON a.job_id=j.id JOIN companies c ON j.company_id=c.id WHERE 1=1"""
    params=[]
    if status:
        sql += " AND a.status=?"; params.append(status)
    if q:
        sql += " AND (u.name LIKE ? OR u.student_no LIKE ? OR j.title LIKE ? OR c.name LIKE ?)"
        like=f"%{q}%"; params += [like]*4
    sql += " ORDER BY a.updated_at DESC"
    rows = query_all(sql, params)
    return render_template("admin_applications.html", applications=rows)


@app.post("/admin/applications/<int:app_id>/status")
@admin_required
def admin_application_status(app_id):
    status = request.form.get("status")
    if status not in {"已投递","面试中","已录用","已拒绝","已撤回"}:
        abort(400)
    execute("UPDATE applications SET status=?, updated_at=? WHERE id=?", (status, now_str(), app_id))
    log_action("更新申请状态", f"申请ID {app_id} -> {status}")
    flash("申请状态已更新。", "success")
    return redirect(request.referrer or url_for("admin_applications"))


@app.route("/admin/interviews", methods=["GET", "POST"])
@admin_required
def admin_interviews():
    if request.method == "POST":
        app_id = request.form.get("application_id")
        execute("DELETE FROM interviews WHERE application_id=?", (app_id,))
        execute("""INSERT INTO interviews(application_id,interview_time,method,location,contact,note,status,created_at)
                   VALUES(?,?,?,?,?,?,?,?)""",
                (app_id, request.form.get("interview_time"), request.form.get("method"), request.form.get("location"), request.form.get("contact"), request.form.get("note"), "待参加", now_str()))
        execute("UPDATE applications SET status='面试中', updated_at=? WHERE id=?", (now_str(), app_id))
        log_action("安排面试", f"申请ID {app_id}")
        flash("面试安排已保存。", "success")
        return redirect(url_for("admin_interviews"))
    applications = query_all("""SELECT a.id, u.name student_name, j.title, c.name company_name FROM applications a
                                JOIN users u ON a.user_id=u.id JOIN jobs j ON a.job_id=j.id JOIN companies c ON j.company_id=c.id
                                WHERE a.status IN ('已投递','面试中') ORDER BY a.id DESC""")
    rows = query_all("""SELECT i.*, a.status application_status, u.name student_name, j.title, c.name company_name
                        FROM interviews i JOIN applications a ON i.application_id=a.id JOIN users u ON a.user_id=u.id
                        JOIN jobs j ON a.job_id=j.id JOIN companies c ON j.company_id=c.id ORDER BY i.interview_time""")
    return render_template("admin_interviews.html", interviews=rows, applications=applications)


@app.route("/admin/companies", methods=["GET", "POST"])
@admin_required
def admin_companies():
    if request.method == "POST":
        try:
            logo = save_upload(request.files.get("logo"), "jobs", ALLOWED_IMAGE_EXT) or "images/logos/default.svg"
        except ValueError:
            flash("企业Logo仅支持常见图片格式。", "danger")
            return redirect(url_for("admin_companies"))
        execute("INSERT INTO companies(name,industry,city,size,logo,description,stage,created_at) VALUES(?,?,?,?,?,?,?,?)",
                (request.form.get("name"),request.form.get("industry"),request.form.get("city"),request.form.get("size"),logo,request.form.get("description"),request.form.get("stage"),now_str()))
        log_action("新增企业", request.form.get("name", ""))
        flash("企业档案已新增。", "success")
        return redirect(url_for("admin_companies"))
    return render_template("admin_companies.html", companies=query_all("SELECT * FROM companies ORDER BY id DESC"))


@app.route("/admin/users")
@admin_required
def admin_users():
    rows = query_all("""SELECT u.*, (SELECT COUNT(*) FROM applications a WHERE a.user_id=u.id) app_count
                        FROM users u ORDER BY u.id DESC""")
    return render_template("admin_users.html", users=rows)


@app.route("/admin/users/<int:user_id>/edit", methods=["GET", "POST"])
@admin_required
def admin_user_edit(user_id):
    user = query_one("SELECT * FROM users WHERE id=?", (user_id,))
    if not user: abort(404)
    if request.method == "POST":
        avatar = user["avatar"]
        try:
            avatar = save_upload(request.files.get("avatar"), "avatars", ALLOWED_IMAGE_EXT) or avatar
        except ValueError:
            flash("头像格式不支持。", "danger")
            return redirect(url_for("admin_user_edit", user_id=user_id))
        password_sql = ""
        params = [request.form.get("name"),request.form.get("college"),request.form.get("email"),request.form.get("phone"),request.form.get("student_no"),request.form.get("bio"),avatar]
        new_password = request.form.get("new_password", "")
        if new_password:
            password_sql = ", password=?"
            params.append(generate_password_hash(new_password))
        params.append(user_id)
        execute(f"UPDATE users SET name=?,college=?,email=?,phone=?,student_no=?,bio=?,avatar=?{password_sql} WHERE id=?", params)
        log_action("编辑用户档案", f"用户ID {user_id}")
        flash("用户档案已保存。", "success")
        return redirect(url_for("admin_users"))
    return render_template("admin_user_edit.html", user=user)


@app.route("/admin/notices", methods=["GET", "POST"])
@admin_required
def admin_notices():
    if request.method == "POST":
        execute("INSERT INTO notices(title,content,level,published_at) VALUES(?,?,?,?)",
                (request.form.get("title"),request.form.get("content"),request.form.get("level"),now_str()))
        log_action("发布公告", request.form.get("title", ""))
        flash("公告已发布。", "success")
        return redirect(url_for("admin_notices"))
    return render_template("admin_notices.html", notices=query_all("SELECT * FROM notices ORDER BY id DESC"))


@app.post("/admin/notices/<int:notice_id>/delete")
@admin_required
def admin_notice_delete(notice_id):
    execute("DELETE FROM notices WHERE id=?", (notice_id,))
    log_action("删除公告", f"公告ID {notice_id}")
    flash("公告已删除。", "info")
    return redirect(url_for("admin_notices"))


@app.route("/admin/analytics")
@admin_required
def analytics():
    category = query_all("SELECT category label, COUNT(*) value FROM jobs GROUP BY category ORDER BY value DESC")
    status = query_all("SELECT status label, COUNT(*) value FROM applications GROUP BY status ORDER BY value DESC")
    companies_rank = query_all("""SELECT c.name label, COUNT(a.id) value FROM companies c
                                  LEFT JOIN jobs j ON j.company_id=c.id LEFT JOIN applications a ON a.job_id=j.id
                                  GROUP BY c.id ORDER BY value DESC LIMIT 6""")
    trend = query_all("""SELECT substr(applied_at,1,10) label, COUNT(*) value FROM applications
                          GROUP BY substr(applied_at,1,10) ORDER BY label""")
    funnel = {
        "岗位浏览": query_one("SELECT COUNT(*) c FROM jobs")["c"] * 12,
        "收藏": query_one("SELECT COUNT(*) c FROM favorites")["c"],
        "投递": query_one("SELECT COUNT(*) c FROM applications")["c"],
        "面试": query_one("SELECT COUNT(*) c FROM applications WHERE status IN ('面试中','已录用')")["c"],
        "录用": query_one("SELECT COUNT(*) c FROM applications WHERE status='已录用'")["c"],
    }
    return render_template("analytics.html", category=category, status=status, companies_rank=companies_rank, trend=trend, funnel=funnel)


@app.route("/admin/logs")
@admin_required
def logs():
    rows = query_all("""SELECT l.*, u.name user_name, u.username FROM operation_logs l
                        JOIN users u ON l.user_id=u.id ORDER BY l.id DESC LIMIT 200""")
    return render_template("logs.html", logs=rows)


@app.route("/admin/export/applications.csv")
@admin_required
def export_applications():
    rows = query_all("""SELECT a.id,u.name,u.student_no,u.college,j.title,c.name company_name,a.status,a.applied_at,a.updated_at
                        FROM applications a JOIN users u ON a.user_id=u.id JOIN jobs j ON a.job_id=j.id
                        JOIN companies c ON j.company_id=c.id ORDER BY a.id DESC""")
    sio = io.StringIO()
    writer = csv.writer(sio)
    writer.writerow(["申请ID","学生姓名","学号","学院","岗位","企业","状态","投递时间","更新时间"])
    for r in rows:
        writer.writerow(list(r))
    data = "\ufeff" + sio.getvalue()
    return Response(data, mimetype="text/csv", headers={"Content-Disposition":"attachment; filename=applications.csv"})


@app.route("/uploads/<path:filename>")
def uploads(filename):
    return send_from_directory(UPLOAD_DIR, filename)


@app.errorhandler(403)
def forbidden(_e):
    return render_template("error.html", code=403, message="你没有权限访问该页面。"), 403


@app.errorhandler(404)
def not_found(_e):
    return render_template("error.html", code=404, message="页面不存在或数据已被移除。"), 404


if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=False)
