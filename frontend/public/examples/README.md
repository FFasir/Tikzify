# 示例图片目录说明

这个目录用于存放示例库的预览图片。

## 如何使用本地图片

### 步骤 1：准备图片文件
1. 将你的示例预览图片（建议尺寸：280x150 像素）放在 `frontend/public/examples/` 目录下
2. 建议命名格式：`example1.png`, `example2.png` 等，或使用有意义的名称如 `triangle.png`, `pie-chart.png`

### 步骤 2：更新代码
在 `frontend/src/views/ExamplesPage.vue` 中，将示例数据的 `previewUrl` 改为本地路径：

```javascript
{
  id: 1,
  title: '直角三角形',
  // ... 其他字段
  previewUrl: '/examples/example1.png',  // 本地图片路径
}
```

**注意**：路径以 `/` 开头，因为 `public` 目录下的文件会被直接映射到网站根目录。

## 其他图片使用方式

### 方式 1：使用在线图片 URL
```javascript
previewUrl: 'https://example.com/images/triangle.png'
```

### 方式 2：使用占位图片服务（当前使用的方式）
```javascript
previewUrl: 'https://via.placeholder.com/280x150/4A90E2/FFFFFF?text=直角三角形'
```

### 方式 3：使用 base64 编码（适合小图片）
```javascript
previewUrl: 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAA...'
```

## 图片规格建议

- **尺寸**：280x150 像素（宽x高）
- **格式**：PNG、JPG、WebP 均可
- **大小**：建议每个图片不超过 100KB，以保证加载速度

## 示例目录结构

```
frontend/
├── public/
│   └── examples/
│       ├── example1.png      # 直角三角形
│       ├── example2.png      # 圆形饼图
│       ├── example3.png      # 正弦函数图像
│       └── ...               # 其他示例图片
└── src/
    └── views/
        └── ExamplesPage.vue  # 示例页面代码
```

