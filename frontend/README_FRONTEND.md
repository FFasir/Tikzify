# 前端运行说明

## 快速开始

### 1. 安装依赖

```bash
cd frontend
npm install
```

### 2. 启动开发服务器

```bash
npm run dev
# 或
npm run serve
```

前端将在 `http://localhost:3000` 启动

## 配置

### API 地址配置

默认后端API地址为 `http://localhost:8000/api/v1`

如果需要修改，可以：

1. 创建 `.env` 文件（在 `frontend` 目录下）：
```env
VUE_APP_API_BASE_URL=http://localhost:8000/api/v1
```

2. 或者修改 `src/utils/api.js` 中的 `API_BASE_URL` 常量

## 注意事项

1. **确保后端服务已启动**：前端需要后端API服务运行在 `http://localhost:8000`

2. **CORS配置**：后端已配置允许所有来源的CORS请求，开发环境无需额外配置

3. **Token存储**：登录成功后，access_token会保存在 `localStorage` 中

## 项目结构

```
frontend/
├── src/
│   ├── components/     # 公共组件
│   ├── views/          # 页面组件
│   ├── router/         # 路由配置
│   ├── store/          # 状态管理（Pinia）
│   ├── utils/          # 工具函数（包括API调用）
│   └── styles/         # 样式文件
├── public/             # 静态资源
└── package.json        # 项目配置
```

## 开发

- 登录页面：`/login`
- 注册页面：`/register`
- 首页：`/`

## Excalidraw 页面

- 项目已添加 `Excalidraw` 的依赖，如果你还没有安装依赖，请先在 `frontend` 目录执行：

```bash
npm install
# 或者
yarn
```

- 运行开发服务器后，可访问： `http://localhost:3000/#/excalidraw` 来打开 Excalidraw 编辑器页面。

- 说明：Excalidraw 是 React 组件，我们在 `src/components/ExcalidrawComponent.vue` 中通过 `react-dom/client` 将它挂载到 Vue 页面。若你的构建环境有自定义 Babel 配置，确保包含 React 支持（例如 `@babel/preset-react`）。

## 构建生产版本

```bash
npm run build
```

构建后的文件在 `dist/` 目录中

