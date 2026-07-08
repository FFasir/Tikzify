# 后端代码说明（src 目录）

本文档针对 src 目录内的后端代码进行说明，帮助你快速理解整体架构、核心流程和主要模块职责，便于后续维护与扩展。

---

## 一、整体概览

本项目后端基于 FastAPI + SQLAlchemy + 异步数据库，提供如下核心能力：

- 用户注册、登录、鉴权与个人信息管理
- 草图文件上传与管理（含历史记录）
- 调用多种大模型（OpenAI、Claude、LLaVA）根据草图与文字描述生成 TikZ 代码
- 将 TikZ 代码编译为 PDF / SVG / PNG 等格式并生成预览
- 任务队列与异步生成（结合 Celery/后台任务）
- 日志记录与系统操作审计

代码整体采用典型的“分层架构”：

- API 层（app/api）：只负责 HTTP 协议与路由，不写业务细节
- Service 层（app/services）：封装业务逻辑，组合不同资源
- Model / Schema 层（app/models, app/schemas）：定义数据库实体与接口返回结构
- 工具与基础设施层（app/core, app/utils, app/ml, app/services/compile_service 等）：提供通用能力

---

## 二、目录结构简介

以下仅列出与后端相关、常用的关键目录和文件：

- app/main.py：FastAPI 应用入口（含路由注册、CORS、静态资源挂载等）
- app/lifespan.py：应用生命周期管理（启动/关闭时的初始化与清理）
- app/database.py：数据库连接与 AsyncSession 的创建
- app/dependencies.py：FastAPI 依赖注入（数据库会话、当前用户等）
- app/celery_app.py：Celery 配置与任务队列集成

- app/api/v1/health.py：健康检查接口
- app/api/v1/user.py：用户相关接口（注册、登录、重置密码、当前用户信息）
- app/api/v1/sketch.py：草图与 TikZ 任务相关接口（上传、生成、状态查询、结果查询、下载/预览等）

- app/core/config.py：全局配置（读取环境变量，如数据库、模型、编译工具路径等）
- app/core/security.py：认证与鉴权相关逻辑（密码哈希、JWT 生成与校验等）
- app/core/logger.py：统一日志配置

- app/models/base.py：SQLAlchemy 基类（含公共字段/基类配置）
- app/models/user.py：用户表结构
- app/models/sketch.py：草图/上传文件相关数据表
- app/models/generation.py：生成任务与结果相关数据表
- app/models/file_storage.py, app/models/history.py 等：其它业务相关实体

- app/schemas/user.py：用户相关 Pydantic 模型（请求/响应）
- app/schemas/sketch.py：草图与生成任务相关的请求/响应模型
- app/schemas/generation.py：生成结果数据传输结构

- app/services/user_service.py：用户注册、登录、密码重置等业务逻辑
- app/services/tikz_service.py：TikZ 生成核心服务（调用模型 → 提取 TikZ → 调用编译服务 → 存储结果）
- app/services/compile_service.py：TeX/TikZ 编译与预览文件生成
- app/services/file_service.py：上传文件和静态资源的存储、删除等
- app/services/cleanup_service.py：清理过期任务/文件等后台维护逻辑

- app/ml/clients/openai.py：与 OpenAI 接口的封装（含图文模型）
- app/ml/clients/claude.py：与 Claude 的封装
- app/ml/clients/llava.py：本地 LLaVA 模型封装（懒加载、大模型推理）
- app/ml/image_preprocess.py：图像预处理（如缩放、裁剪等，为模型与编译服务做准备）

- app/utils/file_utils.py：文件路径、读写等常用工具
- app/utils/image.py：图像格式与转换相关工具
- app/utils/tikz_renderer.py：与 TikZ 渲染相关的辅助函数

- app/static/outputs/：TikZ 编译生成的中间/最终文件（tex, pdf, svg, png 等）
- app/static/uploads/：前端上传的草图文件

- scripts/check_db.py：数据库连接/迁移相关的辅助脚本

- tests/：后端测试用例（单元测试与集成测试）

---

## 三、核心业务流程

### 1. 用户与鉴权

1. 用户通过前端注册/登录页面提交请求
2. app/api/v1/user.py 接收请求并调用 app/services/user_service.py
3. user_service 内部使用 app/models/user.py 对应的数据表进行读写，使用 app/core/security.py 完成密码哈希和 JWT 生成
4. 后续需要鉴权的接口，通过依赖项（如 dependencies.get_current_user）解析并验证 JWT，确保用户身份合法

### 2. 草图上传与任务创建

1. 用户在前端上传草图图片（或选择已有草图），填写文字描述与模型选项
2. 请求发送至 app/api/v1/sketch.py 的上传/生成接口
3. 接口通过 app/services/file_service.py 将图片保存到 app/static/uploads 中
4. 在数据库中创建相应的草图记录（app/models/sketch.py）和生成任务记录（app/models/generation.py），任务状态通常为 PENDING/PROCESSING 等
5. 同时触发后台异步任务（可以是 asyncio.create_task，也可以是 Celery 任务），由 app/services/tikz_service.py 执行实际的“生成 TikZ + 编译”逻辑

### 3. 模型调用（OpenAI / Claude / LLaVA）

在 tikz_service 中，根据用户选择的模型类型调用不同的客户端：

- OpenAI：使用 app/ml/clients/openai.py，将草图图像转为 base64，结合用户文字描述，构造提示并调用图文大模型
- Claude：使用 app/ml/clients/claude.py，构造多模态请求
- LLaVA：使用 app/ml/clients/llava.py，懒加载本地模型与处理器，将图像与提示文本一起送入模型进行推理

模型返回的通常是一段包含 TikZ 代码的文本。tikz_service 会：

1. 对文本进行清洗与截取（例如提取 \begin{tikzpicture} ... \end{tikzpicture} 之间的内容）
2. 做必要的健壮性处理：若模型输出太短或完全无效，可回退到空的 tikzpicture 结构，并记录日志方便排查
3. 将最终的 TikZ 代码保存到数据库，并传递给编译服务

### 4. TikZ 编译与预览生成

1. tikz_service 调用 app/services/compile_service.py
2. compile_service 将 TikZ 代码包裹在最小可编译的 LaTeX 文档中，写入 app/static/outputs 下的 task_X.tex
3. 通过系统中的 TeX 引擎（如 pdflatex/xelatex/lualatex）编译生成 PDF
4. 尝试使用 pdftocairo 或 pdf2svg 生成 SVG 预览；如有必要再通过 PyMuPDF 等生成 PNG 预览
5. 编译过程中产生的 stdout/stderr 会被采集到日志中（注意已对 None 做了处理，避免字符串拼接异常），并在出错时附加到任务结果/日志表中，便于排查
6. 编译成功后，会在数据库中写入生成结果记录（如 PDF 路径、预览图片路径、原始 TikZ 代码等）
7. 前端通过轮询或主动查询接口获取任务状态与结果，展示生成的图像和 TikZ 代码，并提供下载/复制功能

---

## 四、主要模块职责

### 1. app/main.py

- 创建 FastAPI 应用实例（支持工厂模式）
- 注册 v1 版本的各个路由（health, user, sketch 等）
- 配置 CORS，允许前端域名访问
- 挂载静态文件目录（如 /static 指向 app/static），供前端直接访问生成的 PDF/SVG/PNG

### 2. app/api/v1

- health.py：简单健康检查（如 /health），用于存活探针与基础监控
- user.py：用户相关 RESTful 接口，统一使用 user_service 处理业务，不直接操作数据库
- sketch.py：
	- 上传草图文件、创建生成任务
	- 查询任务状态与结果
	- 预览/下载生成的 PDF/SVG/PNG
	- 清理历史任务等

这一层不做复杂业务逻辑，主要负责：参数校验、路由声明、依赖注入和返回统一格式的响应。

### 3. app/services

- user_service.py：
	- 注册新用户（校验重复、密码哈希）
	- 登录与鉴权（校验密码、生成 JWT）
	- 重置密码、更新信息等

- tikz_service.py：
	- 根据任务 ID 或入参组装调用链：读取草图与描述 → 调用对应大模型 → 提取/整理 TikZ 代码 → 调用编译服务 → 更新数据库任务状态与结果
	- 处理生成过程中可能出现的异常（模型异常、编译异常、文件读写异常），记录到系统日志与任务日志

- compile_service.py：
	- 选择合适的 TeX 引擎与工具（支持通过环境变量覆盖）
	- 负责具体的命令行调用与返回解析
	- 统一封装编译过程中的所有路径处理与日志收集

- file_service.py：
	- 负责把上传的文件安全地保存到指定目录
	- 提供删除、查找等常用操作

- cleanup_service.py：
	- 根据策略定期清理过期的任务、日志或中间文件

### 4. app/ml

- image_preprocess.py：
	- 针对不同模型的输入要求，对草图图像进行预处理（尺寸、格式等）

- clients/openai.py / claude.py / llava.py：
	- 针对不同模型封装统一的 generate_xxx_response 接口：
		- 接收文本提示与图像
		- 做必要的编码（如图像转 base64）
		- 调用外部 SDK 或本地模型
		- 返回原始文本输出，交由 tikz_service 做进一步处理

### 5. app/models 与 app/schemas

- models：
	- 使用 SQLAlchemy 描述数据库表结构（字段类型、关系、约束）
	- 典型的实体包括 User、Sketch、GenerationTask、GenerationResult 等

- schemas：
	- 使用 Pydantic 定义 HTTP 请求和响应的结构
	- 避免 API 直接暴露数据库表结构，便于接口演进与兼容

### 6. app/utils

- file_utils.py：通用文件操作
- image.py：图像处理辅助函数
- tikz_renderer.py：TikZ 生成/渲染相关工具函数（例如调用编译服务、构造最小示例等）

---

## 五、运行与开发建议

下面是后端开发中常用的一些操作（具体以根目录 README 为准）：

- 安装依赖（推荐使用虚拟环境）：

	```bash
	pip install -r requirements.txt
	```

- 启动开发环境（示例）：

	```bash
	uvicorn app.main:app --reload --factory
	```

- 运行测试：

	```bash
	pytest
	```

- 环境变量：
	- 数据库连接串（如 DATABASE_URL）
	- 外部模型/服务的 API Key（如 OpenAI、Claude）
	- 本地 LLaVA 模型路径、TeX 编译工具路径等

具体环境变量的名字与默认值请查看 app/core/config.py 以及项目根目录的 .env 示例。

---

## 六、设计原则与后续扩展建议

- 模块化与高内聚：保持每个 service 只关注单一业务场景（例如 user_service 只处理用户逻辑，tikz_service 只处理 TikZ 生成链路）
- 低耦合：API 层不直接依赖具体模型实现，通过 service 与 ml/clients 之间的接口隔离，方便后续增加新的模型或替换已有模型
- 信息隐藏：数据库访问和第三方调用都通过封装模块暴露有限接口，外部只关心“做什么”，不关心“怎么做”
- 可扩展性：
	- 若要接入新的大模型，只需在 app/ml/clients 中新增一个客户端，并在 tikz_service 中增加分支
	- 若要支持新的输出格式（如高分辨率 PNG），可在 compile_service 中追加转换步骤
	- 若要增加更多业务实体，可在 models 与 schemas 中新增对应定义，再通过 services 暴露业务接口

当你在此基础上新增功能时，建议优先考虑：

1. 是否可以复用或扩展现有的 service / client
2. 是否需要新增独立模块，避免在现有文件中堆积过多逻辑
3. 是否需要补充或更新 tests 目录中的测试用例，确保核心流程在修改后依然稳定

---

如需对某一具体模块（例如 tikz_service 或 llava 客户端）的实现细节做更深入分析，可以在对应文件中补充更细的注释，或在 doc 目录下新增专题文档。

