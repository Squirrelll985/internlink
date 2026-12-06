# InternLink · 高校实习岗位与申请管理系统

本地教学项目，覆盖岗位浏览、收藏、申请和面试管理。首次运行生成 SQLite 教学库。

## 系统截图

[登录与注册](#登录与注册) · [学生端](#学生端) · [管理端](#管理端) · [本地启动](#启动)

### 登录与注册

#### 登录页

学生和管理员从同一入口登录，登录后按角色显示对应菜单。

![登录页的运行截图](docs/screenshots/login.jpg)

#### 学生注册

填写账号、姓名、密码、学院和邮箱，创建可浏览岗位和投递申请的学生账号。

![学生注册的运行截图](docs/screenshots/register.jpg)

### 学生端

#### 学生工作台

在首页查看精选岗位、个人投递进展、最近动态和就业公告。

![学生工作台的运行截图](docs/screenshots/dashboard.jpg)

#### 实习岗位中心

按关键词、岗位方向和城市查找实习，直接从卡片查看详情、收藏或进入投递。

![实习岗位中心的运行截图](docs/screenshots/jobs.jpg)

#### 岗位详情

查看岗位职责、任职要求、薪资、招聘人数和企业介绍，再决定是否投递。

![岗位详情的运行截图](docs/screenshots/job-detail.jpg)

#### 数据分析岗位详情

查看数据分析实习的技能要求、工作安排和企业信息。已投递时可直接打开申请进度。

![数据分析岗位详情的运行截图](docs/screenshots/data-job.jpg)

#### 投递申请

填写求职说明，可附上 PDF、DOC 或 DOCX 简历。提交后可在申请进度查看结果。

![投递申请的运行截图](docs/screenshots/apply-job.jpg)

#### 申请进度

查看投递、面试、录用与拒绝状态，以及已安排的面试时间。仍处于已投递状态的申请可撤回。

![申请进度的运行截图](docs/screenshots/applications.jpg)

#### 收藏岗位

集中查看已收藏的实习，重新打开详情或取消收藏。

![收藏岗位的运行截图](docs/screenshots/favorites.jpg)

#### 企业库

浏览企业的行业、城市、规模、发展阶段和开放岗位数量。

![企业库的运行截图](docs/screenshots/companies.jpg)

#### 通知公告

查看岗位上新、求职材料提醒和就业活动通知。

![通知公告的运行截图](docs/screenshots/notices.jpg)

#### 个人中心

维护头像、联系方式和求职简介，也可以修改登录密码。

![个人中心的运行截图](docs/screenshots/profile.jpg)

#### 手机端岗位中心

窄屏下筛选区和岗位卡片纵向排列，可以直接浏览岗位和发起投递。

![手机端岗位中心的运行截图](docs/screenshots/mobile-jobs.jpg)

### 管理端

#### 管理员工作台

查看开放岗位、合作企业、申请数量、面试安排和最新申请。

![管理员工作台的运行截图](docs/screenshots/admin-dashboard.jpg)

#### 后台岗位管理

集中查看岗位列表，从这里进入发布、编辑或关闭岗位。

![后台岗位管理的运行截图](docs/screenshots/admin-jobs.jpg)

#### 发布岗位与默认封面

填写企业、岗位信息和招聘要求，可预览默认封面，也可以上传自己的配图。

![发布岗位与默认封面的运行截图](docs/screenshots/admin-new-job.jpg)

#### 编辑岗位

修改招聘条件、人数、截止日期和岗位状态，并预览当前封面。

![编辑岗位的运行截图](docs/screenshots/admin-edit-job.jpg)

#### 申请审核与导出

按姓名、学号、岗位、企业或申请状态查询记录，更新审核状态，并通过页面按钮导出申请 CSV。

![申请审核与导出的运行截图](docs/screenshots/admin-applications.jpg)

#### 面试安排

选择一条申请，填写面试时间、方式、地点和联系人，再查看已安排的记录。

![面试安排的运行截图](docs/screenshots/admin-interviews.jpg)

#### 后台企业档案

新增合作企业并填写行业、城市、规模及发展阶段，可上传企业标识。

![后台企业档案的运行截图](docs/screenshots/admin-companies.jpg)

#### 后台学生档案

检索学生账号和基本档案，打开单个学生的维护页面。

![后台学生档案的运行截图](docs/screenshots/admin-users.jpg)

#### 编辑学生档案

更新头像和联系方式，维护个人简介，必要时重置密码。

![编辑学生档案的运行截图](docs/screenshots/admin-edit-user.jpg)

#### 发布与管理公告

填写标题、内容和公告级别，发布后在学生端展示。

![发布与管理公告的运行截图](docs/screenshots/admin-notices.jpg)

#### 实习统计

查看岗位方向分布、申请状态、热门企业和投递趋势。

![实习统计的运行截图](docs/screenshots/admin-analytics.jpg)

#### 操作日志

按时间查看登录、投递和管理操作的记录。

![操作日志的运行截图](docs/screenshots/admin-logs.jpg)

## 启动

~~~powershell
python -m pip install -r requirements.txt
python app.py
~~~

打开启动日志中的本地地址。可使用学生教学账号 `student` / `student123`，或管理员 `admin` / `admin123`。演示数据与账号仅用于本机练习。

## 图片来源

岗位封面、企业行业场景、登录背景和演示头像使用 [Pexels 摄影素材](docs/photos.md)。企业名称、标识及用户档案用于教学演示。
