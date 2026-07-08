### 一、演示α版本是否按照开发计划完成。

---

### 二、汇报构件设计是否符合以下原则 结合代码讲解。如不符合，如何解决。

##### 1.设计应该模块化，模块数量应合理	具体讲解多少模块，每个模块规模

`app/schemas`  Pydantic 请求/响应 DTO，隔离 DB 模型：不直接把数据库模型暴露给接口层，从而降低耦合、提升安全性和可维护性  **DTO = Data Transfer Object（数据传输对象）**

---

##### 2.接口设计应符合里氏替换原则	具体讲解哪些类，哪些对象符合

**对象/类：** `BaseRepository[ModelType] `  src\app\repositories\base.py

某些表主键不是 `id`，子类就无法复用该方法。

解决：所有模型都必须有 `id` || 让 BaseRepository 不强绑 `id`

---

##### 3.接口设计应符合信息隐藏原则	具体讲解隐藏的内容和隐藏的好处

A. `schemas` 隐藏数据库实现细节（强信息隐藏）src\app\schemas\sketch.py

隐藏的内容：**不暴露** SQLAlchemy 模型结构	对外只暴露“接口需要的数据”

隐藏的好处：

- 数据库表结构变更（加字段/改关系）时，API 返回结构可以保持兼容
- 安全性更好：避免把内部路径、敏感字段直接返回给前端

B. `utils` 隐藏底层细节（轻量信息隐藏）

隐藏的内容：文件命名规则（uuid、时间戳拼接）不暴露给上层业务

​		       目录创建使用的细节不暴露给调用方

隐藏的好处：未来要改命名策略  只改工具函数，不影响 service/API

---

##### 4.构件设计应符合高内聚性原则	具体讲解方法的业务逻辑体现内聚

A. `BaseRepository` 内聚：只做“数据访问” src\app\repositories\base.py

方法都围绕同一职责：**对某个 model 的 CRUD 与查询**

没混入：HTTP 逻辑、模型调用、文件系统、编译逻辑

B. `file_utils.py`内聚：只做“文件相关的小工具”  src\app\utils\file_utils.py

文件短小、功能集中，不掺杂业务状态/DB 操作 => 非常标准的高内聚工具模块

C. `schemas/sketch.py` 内聚：只做“接口 DTO”

里面都是 Pydantic 模型（请求/响应结构）

不包含数据库查询/业务流程 => schema 层内聚点明确：**数据形状**

**DB 变化→repo；接口字段变化→schema；文件策略变化→utils**

---

##### 5.构件设计应符合低耦合性原则	具体讲解变化后低耦合的好处

A. 分层依赖方向清晰

你们当前结构：

```txt
api
 └── services
      ├── repositories
      │    └── models
      ├── utils
      └── ml

schemas  ←─ api / services 使用
(utils 不反向依赖 services / models)
```

**低耦合的直接好处：变化时影响面小**

- 改文件命名规则：只动 file_utils.py
- 改返回字段/新增字段：只动 `schemas/sketch.py`（以及对应路由的响应声明）
- 换 DB 查询实现：只动 `repositories/*` 或 service 的数据访问部分

B. Repository 把 SQL 查询从业务里解耦

- service 不必到处写 `select(...)`，只依赖“仓储提供的能力”

`BaseRepository` 里每个写操作都直接 `commit()`：`create/update/delete` 都提交事务。
**耦合问题：**

- service 想把多个操作放在一个事务里（例如创建任务+写日志+写结果），会被 repo 的自动提交打断
- 事务边界分散，错误回滚与一致性更难控

**解决思路：**

- 让 repository 只负责 `add/execute`，不负责 `commit()`
- 由 service（或 Unit of Work）统一控制 `commit/rollback`

```txt
浏览器
  ↓
FastAPI (async 路由)
  ├─ 轻量同步调用 → asyncio.to_thread（线程池）
  │
  └─ 重任务 → Redis（broker） → Celery Worker（进程）
                               ↓
                         可能再调用：
                         - 本地模型
                         - OpenAI（内部再用 to_thread）
                               ↓
                         结果写回 Redis（backend）
```

---

### 三、汇报UI设计是否符合以下原则，结合具体界面讲解，如不符合，讲解应如何解决。

| 序号 | 原则                         | 描述                           |
| ---- | ---------------------------- | ------------------------------ |
| 1    | UI界面设计应保持一致         | 具体结合字体、颜色和风格等说明 |
| 2    | UI界面应减少用户记忆         | 具体结合实现界面和元素说明     |
| 3    | UI界面应尽量利用人机交互对象 | 具体结合实现界面和元素说明     |
| 4    | UI界面应保持清楚的视觉层次   | 具体结合界面布局设计说明       |
| 5    | UI界面应尽量利用习惯用法     | 具体结合实现界面和元素说明     |
