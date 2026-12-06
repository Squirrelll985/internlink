# InternLink · 高校实习岗位与申请管理系统

本地教学项目，覆盖岗位浏览、收藏、申请和面试管理。首次运行生成 SQLite 教学库。

## 系统截图

### 学生端

![实习岗位中心](docs/screenshots/jobs.jpg)

- [登录页](docs/screenshots/login.jpg)
- [学生注册](docs/screenshots/register.jpg)
- [学生工作台](docs/screenshots/dashboard.jpg)
- [实习岗位中心](docs/screenshots/jobs.jpg)
- [岗位详情](docs/screenshots/job-detail.jpg)
- [数据分析岗位详情](docs/screenshots/data-job.jpg)
- [企业库](docs/screenshots/companies.jpg)
- [申请进度](docs/screenshots/applications.jpg)
- [收藏岗位](docs/screenshots/favorites.jpg)
- [个人中心](docs/screenshots/profile.jpg)
- [手机端岗位中心](docs/screenshots/mobile-jobs.jpg)

### 管理端

- [后台岗位管理](docs/screenshots/admin-jobs.jpg)
- [发布岗位与默认封面](docs/screenshots/admin-new-job.jpg)
- [后台企业档案](docs/screenshots/admin-companies.jpg)
- [后台学生档案](docs/screenshots/admin-users.jpg)
- [申请审核](docs/screenshots/admin-applications.jpg)
- [面试安排](docs/screenshots/admin-interviews.jpg)
- [实习统计](docs/screenshots/admin-analytics.jpg)

## 启动

~~~powershell
python -m pip install -r requirements.txt
python app.py
~~~

打开启动日志中的本地地址。可使用学生教学账号 `student` / `student123`，或管理员 `admin` / `admin123`。演示数据与账号仅用于本机练习。

## 图片来源

岗位封面、企业行业场景、登录背景和演示头像使用 [Pexels 摄影素材](docs/photos.md)。企业名称、标识及用户档案用于教学演示。
