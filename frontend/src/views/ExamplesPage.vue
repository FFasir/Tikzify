<template>
  <div class="examples-page">
    <!-- 主体内容 -->
    <div class="bd">
      <div class="wrapper">
        <div class="content-area">
          <div class="content-header">
            <h1>TikZ 示例库</h1>
            <div class="category-filter">
              <select v-model="selectedCategory">
                <option value="">所有分类</option>
                <option value="geometry">几何图形</option>
                <option value="chart">图表</option>
                <option value="diagram">图表/流程图</option>
                <option value="math">数学公式</option>
                <option value="circuit">电路图</option>
              </select>
              <select v-model="selectedDifficulty">
                <option value="">所有难度</option>
                <option value="easy">简单</option>
                <option value="medium">中等</option>
                <option value="hard">困难</option>
              </select>
            </div>
          </div>
          
          <div class="examples-grid">
            <div class="example-card" v-for="(example, index) in filteredExamples" :key="index">
              <div class="example-preview">
                <div class="example-image">
                  <img
                    v-if="getPreviewSrc(example)"
                    :src="getPreviewSrc(example)"
                    alt="示例预览"
                    @error="markPreviewBroken(example.id)"
                  >
                  <span v-else>{{ example.title || ('示例 ' + (index + 1)) }}</span>
                </div>
                <div class="example-badge" :class="example.difficulty">
                  {{ getDifficultyLabel(example.difficulty) }}
                </div>
              </div>
              <div class="example-info">
                <h3>{{ example.title }}</h3>
                <p>{{ example.description }}</p>
                <div class="example-tags">
                  <span class="tag" v-for="(tag, tagIndex) in example.tags" :key="tagIndex">{{ tag }}</span>
                </div>
              </div>
              <div class="example-actions">
                <!-- <button class="btn-preview" @click="previewExample(example)">预览</button> -->
                <button class="btn-use" @click="useExample(example)">使用此模板</button>
                <button class="btn-download" @click="downloadExample(example)">下载代码</button>
              </div>
            </div>
          </div>
          
          <div class="pagination" v-if="filteredExamples.length > 0">
            <button class="page-btn" :disabled="currentPage === 1" @click="prevPage">上一页</button>
            <span class="page-info">第 {{ currentPage }} 页 / 共 {{ totalPages }} 页</span>
            <button class="page-btn" :disabled="currentPage === totalPages" @click="nextPage">下一页</button>
          </div>
        </div>
        
        <!-- 右侧：侧边栏（已提取为组件） -->
        <RightSidebar
          :active-menu="activeMenu"
          :is-flip-from-home="isFlipFromHome"
          :is-flip-from-sketches="isFlipFromSketches"
          :is-flip-from-examples="isFlipFromExamples"
          :is-flip-from-excalidraw="isFlipFromExcalidraw"
          title="TikZ 示例库"
          content="模板与示例"
        />
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch } from 'vue'
import { toast } from '@/utils/toast'
import { useRoute, useRouter } from 'vue-router'
import { useNavigationStore } from '@/store'
import RightSidebar from '@/components/common/RightSidebar.vue'

export default {
  name: 'ExamplesPage',
  components: { RightSidebar },
  setup() {
    const route = useRoute()
    const router = useRouter()
    const navigationStore = useNavigationStore()

    // public 目录资源在 Vue CLI 下会挂到 BASE_URL；用它拼接可兼容子路径部署
    const baseUrl = (process.env.BASE_URL || '/').replace(/\/?$/, '/')
    const publicUrl = (path) => {
      const raw = String(path || '').trim()
      if (!raw) return ''
      if (raw.startsWith('http://') || raw.startsWith('https://') || raw.startsWith('data:')) return raw
      return baseUrl + raw.replace(/^\//, '')
    }
    
    // 示例数据（包含预览图与 TikZ 示例代码）
    // 图片路径说明：
    // 方式1：本地图片 - 将图片放在 public/examples/ 目录下，使用 '/examples/图片名.png'
    // 方式2：在线图片 - 使用完整的 HTTP/HTTPS URL
    // 方式3：占位图 - 使用占位图片服务，如 'https://via.placeholder.com/280x150?text=示例1'
    // 方式4：base64 - 使用 base64 编码的图片数据（适合小图片）
    const examples = ref([
      { 
        id: 1, 
        title: '直角三角形', 
        description: '直角边3cm×4cm，红色直角符号', 
        category: 'geometry', 
        difficulty: 'easy', 
        tags: ['几何', '三角形'], 
        views: 125, 
        downloads: 89,
        // 示例：使用本地图片（需要将图片放在 public/examples/example1.png）
        // previewUrl: '/examples/example1.png',
        previewUrl: '/examples/example1.png',
        tikzCode: String.raw`\begin{tikzpicture}[scale=1]
\draw[thick] (0,0) -- (4,0) node[midway,below]{3cm};
\draw[thick] (0,0) -- (0,3) node[midway,left]{4cm};
\draw[thick] (0,3) -- (4,0);
\draw[red,thick] (0.6,0) -- (0.6,0.6) -- (0,0.6);
\end{tikzpicture}`
      },
      { 
        id: 2, 
        title: '圆形饼图', 
        description: '分四部分，不同颜色，带百分比标签', 
        category: 'chart', 
        difficulty: 'medium', 
        tags: ['图表', '圆形'], 
        views: 98, 
        downloads: 67,
        previewUrl: '/examples/example2.png',
        tikzCode: String.raw`\begin{tikzpicture}[scale=2]
% Define colors
\definecolor{color1}{RGB}{255,99,71}
\definecolor{color2}{RGB}{60,179,113}
\definecolor{color3}{RGB}{106,90,205}
\definecolor{color4}{RGB}{255,165,0}
% Pie chart data
\def\angleA{108} % 30%
\def\angleB{90}  % 25%
\def\angleC{72}  % 20%
\def\angleD{90}  % 25%
% Draw pie slices
\filldraw[color1] (0,0) -- (0:1) arc (0:\angleA:1) -- cycle;
\filldraw[color2] (0,0) -- (\angleA:1) arc (\angleA:\angleA+\angleB:1) -- cycle;
\filldraw[color3] (0,0) -- (\angleA+\angleB:1) arc (\angleA+\angleB:\angleA+\angleB+\angleC:1) -- cycle;
\filldraw[color4] (0,0) -- (\angleA+\angleB+\angleC:1) arc (\angleA+\angleB+\angleC:360:1) -- cycle;
% Add percentage labels
\node at (\angleA/2:0.7) {\textbf{30\%}};
\node at (\angleA+\angleB/2:0.7) {\textbf{25\%}};
\node at (\angleA+\angleB+\angleC/2:0.7) {\textbf{20\%}};
\node at (\angleA+\angleB+\angleC+\angleD/2:0.7) {\textbf{25\%}};
\end{tikzpicture}`
      },
      { 
        id: 3, 
        title: '正弦函数图像', 
        description: 'y = sin(x)，0到2π，网格背景', 
        category: 'math', 
        difficulty: 'medium', 
        tags: ['函数', '图像'], 
        views: 156, 
        downloads: 102,
        previewUrl: '/examples/example3.png',
        tikzCode: String.raw`\begin{tikzpicture}[scale=1.5]
% 绘制网格背景
\draw[step=0.5,gray!30,very thin] (-0.5,-1.5) grid (7,1.5);
\draw[step=1,gray!50,thin] (-0.5,-1.5) grid (7,1.5);
% 绘制坐标轴
\draw[thick,->] (-0.5,0) -- (7,0) node[anchor=north west] {$x$};
\draw[thick,->] (0,-1.5) -- (0,1.5) node[anchor=south east] {$y$};
% 标记坐标轴刻度
\foreach \x in {1,2,3,4,5,6} {
\draw (\x,0.05) -- (\x,-0.05) node[below] {\footnotesize $\x$};
}
\foreach \y in {-1,1} {
\draw (0.05,\y) -- (-0.05,\y) node[left] {\footnotesize $\y$};
}
% 标记特殊点
\draw (1.57,0.05) -- (1.57,-0.05) node[below] {\footnotesize $\frac{\pi}{2}$};
\draw (3.14,0.05) -- (3.14,-0.05) node[below] {\footnotesize $\pi$};
\draw (4.71,0.05) -- (4.71,-0.05) node[below] {\footnotesize $\frac{3\pi}{2}$};
\draw (6.28,0.05) -- (6.28,-0.05) node[below] {\footnotesize $2\pi$};
% 绘制 y = sin(x) 曲线
\draw[thick,blue,domain=0:6.28,samples=100] plot (\x,{sin(\x r)});
% 添加函数标签
\node[blue] at (5.5,1.2) {$y = \sin(x)$};
% 标记原点
\node[below left] at (0,0) {\footnotesize $O$};
\end{tikzpicture}`
      },
      { 
        id: 4, 
        title: '流程图', 
        description: '简单决策流程图，带箭头和条件判断', 
        category: 'diagram', 
        difficulty: 'hard', 
        tags: ['流程图', '决策'], 
        views: 87, 
        downloads: 45,
        previewUrl: '/examples/example4.png',
        tikzCode: String.raw`\begin{tikzpicture}[
node distance=2cm,
auto,
thick,
decision/.style={diamond, draw, fill=blue!20, text width=4em, text badly centered, inner sep=1pt},
process/.style={rectangle, draw, fill=green!20, text width=5em, text centered, minimum height=2em},
terminal/.style={ellipse, draw, fill=red!20, text width=4em, text centered}
]
% 开始节点
\node [terminal] (start) {开始};
% 第一个处理步骤
\node [process, below of=start] (process1) {输入数据};
% 决策节点
\node [decision, below of=process1] (decision1) {条件判断};
% 左分支 - 是
\node [process, left of=decision1, xshift=-3cm] (process2) {执行操作A};
% 右分支 - 否
\node [process, right of=decision1, xshift=3cm] (process3) {执行操作B};
% 汇合节点
\node [process, below of=decision1, yshift=-2cm] (process4) {输出结果};
% 结束节点
\node [terminal, below of=process4] (end) {结束};
% 连接线和箭头
\draw [->] (start) -- (process1);
\draw [->] (process1) -- (decision1);
\draw [->] (decision1) -- node {是} (process2);
\draw [->] (decision1) -- node {否} (process3);
\draw [->] (process2) |- (process4);
\draw [->] (process3) |- (process4);
\draw [->] (process4) -- (end);
\end{tikzpicture}`
      },
      { 
        id: 5, 
        title: '网络拓扑图', 
        description: '网络节点连接图，带标签和连接线', 
        category: 'diagram', 
        difficulty: 'hard', 
        tags: ['网络', '拓扑'], 
        views: 112, 
        downloads: 78,
        previewUrl: '/examples/example5.png',
        tikzCode: String.raw`\begin{tikzpicture}[line cap=round,line join=round,thick]
% coordinates
\coordinate (A) at (0,0);
\coordinate (B) at (8,0);
\coordinate (C) at (8,4);
\coordinate (D) at (0,4);
% top wire
\draw (D) -- (C);
% bottom wire
\draw (A) -- (B);
% right branch: resistor (vertical, between B and C)
\coordinate (r1) at (8,0.6);
\coordinate (r2) at (8,3.4);
\draw (B) -- (r1);
\draw (r2) -- (C);
\draw (8,0.6) -- ++(0.35,0.22) -- ++(-0.7,0.44) -- ++(0.7,0.44) -- ++(-0.7,0.44) -- ++(0.7,0.44) -- ++(-0.7,0.44) -- ++(0.35,0.22);
\node[anchor=west] at (8.6,2.0) {$R$};
% left branch: source + capacitor in series (vertical, between A and D)
% battery (near bottom)
\coordinate (s1) at (0,0.6);
\coordinate (s2) at (0,1.6);
\draw (A) -- (s1);
\draw (s2) -- (0,2.3);
\draw (-0.4,0.85) -- (0.4,0.85);   % long plate (+)
\draw (-0.22,1.15) -- (0.22,1.15); % short plate (-)
\node[anchor=east] at (-0.6,1.0) {$V$};
\node[anchor=east] at (-0.35,0.85) {$+$};
\node[anchor=east] at (-0.35,1.15) {$-$};
% capacitor (near top)
\coordinate (c1) at (0,2.6);
\coordinate (c2) at (0,3.6);
\draw (0,2.3) -- (c1);
\draw (c2) -- (D);
\draw (-0.35,2.95) -- (0.35,2.95);
\draw (-0.35,3.25) -- (0.35,3.25);
\node[anchor=east] at (-0.6,3.1) {$C$};
\end{tikzpicture}`
      },
      { 
        id: 6, 
        title: '电路图', 
        description: '简单电路示意图，电阻、电容、电源', 
        category: 'circuit', 
        difficulty: 'hard', 
        tags: ['电路', '物理'], 
        views: 76, 
        downloads: 54,
        previewUrl: '/examples/example6.png',
        tikzCode: String.raw`\begin{circuitikz}
\draw
  (0,0) to[battery,l=$V$] (0,3)
  to[R,l=$R$] (3,3)
  to[C,l=$C$] (3,0) -- (0,0);
\end{circuitikz}`
      },
      { 
        id: 7, 
        title: '矩形和正方形', 
        description: '不同尺寸的矩形和正方形示例', 
        category: 'geometry', 
        difficulty: 'easy', 
        tags: ['几何', '矩形'], 
        views: 92, 
        downloads: 65,
        previewUrl: '/examples/example7.png',
        tikzCode: String.raw`\begin{tikzpicture}
\draw[fill=blue!10] (0,0) rectangle (3,2);
\draw[fill=green!10] (4,0) rectangle (6,2);
\draw[fill=red!10] (1,3) rectangle (3,5);
\end{tikzpicture}`
      },
      { 
        id: 8, 
        title: '条形图', 
        description: '横向条形图，带数据标签', 
        category: 'chart', 
        difficulty: 'medium', 
        tags: ['图表', '条形图'], 
        views: 103, 
        downloads: 71,
        previewUrl: '/examples/example8.png',
        tikzCode: String.raw`\begin{tikzpicture}[scale=1]
% 定义颜色
\definecolor{bar1}{RGB}{52, 152, 219}
\definecolor{bar2}{RGB}{46, 204, 113}
\definecolor{bar3}{RGB}{155, 89, 182}
\definecolor{bar4}{RGB}{241, 196, 15}
\definecolor{bar5}{RGB}{231, 76, 60}
% 绘制坐标轴
\draw[thick] (0,0) -- (0,6) node[above] {};
\draw[thick] (0,0) -- (10,0) node[right] {};
% 绘制网格线
\foreach \x in {2,4,6,8,10} {
\draw[gray!30, thin] (\x,0) -- (\x,6);
}
% 绘制横向条形图
% 第一个条形
\fill[bar1] (0,0.5) rectangle (7,1.5);
\node[left] at (0,1) {Category A};
\node[right, white, font=\small\bfseries] at (6.8,1) {70};
% 第二个条形
\fill[bar2] (0,1.8) rectangle (8.5,2.8);
\node[left] at (0,2.3) {Category B};
\node[right, white, font=\small\bfseries] at (8.3,2.3) {85};
% 第三个条形
\fill[bar3] (0,3.1) rectangle (6,4.1);
\node[left] at (0,3.6) {Category C};
\node[right, white, font=\small\bfseries] at (5.8,3.6) {60};
% 第四个条形
\fill[bar4] (0,4.4) rectangle (9,5.4);
\node[left] at (0,4.9) {Category D};
\node[right, white, font=\small\bfseries] at (8.8,4.9) {90};
% 添加x轴刻度标签
\foreach \x in {0,20,40,60,80,100} {
\pgfmathsetmacro{\pos}{\x/10}
\node[below] at (\pos,0) {\x};
}
% 添加轴标签
\node[below] at (5,-0.5) {Values};
\end{tikzpicture}`
      },
      { 
        id: 9, 
        title: '三维坐标系', 
        description: '三维坐标系，带坐标轴标签', 
        category: 'math', 
        difficulty: 'hard', 
        tags: ['数学', '三维'], 
        views: 65, 
        downloads: 42,
        previewUrl: '/examples/example9.png',
        tikzCode: String.raw`\begin{tikzpicture}
\draw[->] (0,0,0) -- (3,0,0) node[right]{$x$};
\draw[->] (0,0,0) -- (0,3,0) node[above]{$y$};
\draw[->] (0,0,0) -- (0,0,3) node[left]{$z$};
\end{tikzpicture}`
      },
      { 
        id: 10, 
        title: '组织结构图', 
        description: '公司组织结构图，层级关系', 
        category: 'diagram', 
        difficulty: 'medium', 
        tags: ['组织', '结构图'], 
        views: 88, 
        downloads: 59,
        previewUrl: '/examples/example10.png',
        tikzCode: String.raw`\begin{tikzpicture}
\node[rectangle,draw] (ceo) {CEO};
\node[rectangle,draw,below left=1.5cm and 1.5cm of ceo] (cto) {CTO};
\node[rectangle,draw,below right=1.5cm and 1.5cm of ceo] (cfo) {CFO};
\node[rectangle,draw,below=1.5cm of cto] (dev) {开发组};
\node[rectangle,draw,below=1.5cm of cfo] (fin) {财务组};
\draw[->] (ceo) -- (cto);
\draw[->] (ceo) -- (cfo);
\draw[->] (cto) -- (dev);
\draw[->] (cfo) -- (fin);
\end{tikzpicture}`
      },
      { 
        id: 11, 
        title: '逻辑门电路', 
        description: '与门、或门、非门逻辑电路', 
        category: 'circuit', 
        difficulty: 'hard', 
        tags: ['电路', '逻辑'], 
        views: 71, 
        downloads: 48,
        previewUrl: '/examples/example11.png',
        tikzCode: String.raw`\begin{tikzpicture}
\usetikzlibrary{arrows.meta,positioning,shapes.gates.logic.US}
\draw
(0,0) node[and gate US, draw, logic gate inputs=nn] (and1) {}
(2,0) node[or gate US, draw, logic gate inputs=nn] (or1) {}
(4,0) node[not gate US, draw] (not1) {}
(and1.output) -- (or1.input 1)
(or1.output) -- (not1.input);
\end{tikzpicture}`
      },
      { 
        id: 12, 
        title: '椭圆和圆形', 
        description: '椭圆和圆形组合图形', 
        category: 'geometry', 
        difficulty: 'medium', 
        tags: ['几何', '椭圆'], 
        views: 82, 
        downloads: 56,
        previewUrl: '/examples/example12.png',
        tikzCode: String.raw`\begin{tikzpicture}
\draw[fill=blue!10] (0,0) circle (1.5cm);
\draw[fill=red!10] (2,0) ellipse (1cm and 1.8cm);
\end{tikzpicture}`
      }
    ])
    
    const selectedCategory = ref('')
    const selectedDifficulty = ref('')
    const currentPage = ref(1)
    const itemsPerPage = 8

    const brokenPreviewById = ref({})
    const markPreviewBroken = (id) => {
      if (!id) return
      brokenPreviewById.value = { ...brokenPreviewById.value, [id]: true }
    }

    const getPreviewSrc = (example) => {
      if (!example) return ''
      const src = example.previewUrl
      if (!src) return ''
      // 如果原图加载失败，自动回退到本地占位图，保证“能看”
      if (brokenPreviewById.value && brokenPreviewById.value[example.id]) {
        return publicUrl('/examples/placeholder.svg')
      }
      return publicUrl(src)
    }

    watch([selectedCategory, selectedDifficulty], () => {
      currentPage.value = 1
    })
    
    const activeMenu = computed(() => {
    // 获取当前路由路径
    const currentPath = route.path

    // 根据路径判断活跃菜单
    if (currentPath === '/') return 'home'
    if (currentPath === '/sketches') return 'sketches'
    if (currentPath === '/examples') return 'examples'
    return ''
    })

    // 判断是否从 HomePage 跳转过来
    const isFlipFromHome = computed(() => navigationStore.previousPageName === 'Home')
    
    // 判断是否从 SketchesPage 跳转过来
    const isFlipFromSketches = computed(() => navigationStore.previousPageName === 'Sketches')
    
    // 判断是否从 ExamplesPage 跳转过来
    const isFlipFromExamples = computed(() => navigationStore.previousPageName === 'Examples')
    // 判断是否从 Home 页面跳转到 Excalidraw（用于触发侧边栏翻转动画）
    const isFlipFromExcalidraw = computed(() => navigationStore.previousPageName === 'Painting')


    // 分类数据
    const categories = ref([
      { id: 'geometry', name: '几何图形', icon: '◉', count: 3 },
      { id: 'chart', name: '图表', icon: '📊', count: 2 },
      { id: 'diagram', name: '图表/流程图', icon: '📈', count: 3 },
      { id: 'math', name: '数学公式', icon: '∑', count: 2 },
      { id: 'circuit', name: '电路图', icon: '⚡', count: 2 }
    ])
    
    // 计算属性
    const filteredExamples = computed(() => {
      let filtered = examples.value
      
      if (selectedCategory.value) {
        filtered = filtered.filter(example => example.category === selectedCategory.value)
      }
      
      if (selectedDifficulty.value) {
        filtered = filtered.filter(example => example.difficulty === selectedDifficulty.value)
      }
      
      // 分页
      const startIndex = (currentPage.value - 1) * itemsPerPage
      const endIndex = startIndex + itemsPerPage
      return filtered.slice(startIndex, endIndex)
    })
    
    const totalPages = computed(() => {
      let filtered = examples.value
      
      if (selectedCategory.value) {
        filtered = filtered.filter(example => example.category === selectedCategory.value)
      }
      
      if (selectedDifficulty.value) {
        filtered = filtered.filter(example => example.difficulty === selectedDifficulty.value)
      }
      
      return Math.ceil(filtered.length / itemsPerPage)
    })
    
    // 方法
    const getDifficultyLabel = (difficulty) => {
      switch(difficulty) {
        case 'easy': return '简单'
        case 'medium': return '中等'
        case 'hard': return '困难'
        default: return '未知'
      }
    }
    
    const selectCategory = (categoryId) => {
      selectedCategory.value = categoryId === selectedCategory.value ? '' : categoryId
      currentPage.value = 1
    }
    
    const previewExample = (example) => {
      // 目前仅简单提示，如需弹窗预览可在此扩展
      toast.info(`预览示例: ${example.title}`)
    }
    
    const useExample = (example) => {
      if (!example) return
      // 参考 SketchesPage 中 viewSketch 的逻辑：
      // 通过 sessionStorage 传递模板信息到首页，再跳转到首页继续编辑/生成
      sessionStorage.setItem('loadedExampleTemplate', JSON.stringify({
        id: example.id,
        title: example.title,
        description: example.description || '',
        tikzCode: example.tikzCode || ''
      }))
      toast.info(`已载入示例模板「${example.title}」，即将跳转到首页`)
      router.push({ path: '/' })
    }
    
    const downloadExample = (example) => {
      if (!example || !example.tikzCode) {
        toast.info('该示例暂无可下载的 TikZ 代码')
        return
      }
      try {
        const blob = new Blob([example.tikzCode], { type: 'text/plain;charset=utf-8' })
        const url = URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        const safeTitle = (example.title || 'tikz_example').replace(/\s+/g, '_')
        a.download = `${safeTitle}.tex`
        document.body.appendChild(a)
        a.click()
        a.remove()
        URL.revokeObjectURL(url)
        toast.success(`已开始下载示例「${example.title}」的 TikZ 代码`)
      } catch (err) {
        console.error('下载示例代码失败:', err)
        toast.error('下载示例代码失败，请稍后重试')
      }
    }
    
    const prevPage = () => {
      if (currentPage.value > 1) {
        currentPage.value--
      }
    }
    
    const nextPage = () => {
      if (currentPage.value < totalPages.value) {
        currentPage.value++
      }
    }
    
    return {
      examples,
      selectedCategory,
      selectedDifficulty,
      currentPage,
      filteredExamples,
      totalPages,
      categories,
      activeMenu,
      isFlipFromHome,
      isFlipFromSketches,
      isFlipFromExamples,
      isFlipFromExcalidraw,
      brokenPreviewById,
      markPreviewBroken,
      getPreviewSrc,
      getDifficultyLabel,
      selectCategory,
      previewExample,
      useExample,
      downloadExample,
      prevPage,
      nextPage
    }
  }
}
</script>

<style scoped>
/* 复用 HomePage 的基础样式 */
li{
  list-style: none;
}

.examples-page {
  margin-top: -60px;
  padding-top: 60px;
}

.examples-page .bd {
  margin-top: 0;
  padding-top: 0;
  min-height: calc(100vh - 60px);
}

.examples-page .header {
  height: 80px;
  background-color: #e7e7e7;
  box-shadow: 1px 1px 10px 1px rgba(0,0,0,0.5);
}

.examples-page .wrapper {
  display: flex;
  margin: 0 auto;
  max-width: 1600px;
  width: 100%;
  padding: 0 20px;
}

.examples-page .header .wrapper {
  justify-content: space-between;
  align-items: center;
}

.examples-page .header .logo {
  height: 80px;
  width: 400px;
  line-height: 80px;
  background: url(./logo2.png) no-repeat left center;
  background-size: 25%;
  padding-left: 100px;
}

.examples-page .header .logo h2 {
  font-size: 20px;
  font-weight: 400;
  padding-top: 5px;
}

.examples-page .header .user {
  display: flex;
  width: 200px;
  height: 60px;
  margin-right: 20px;
}

.examples-page .header .user a {
  line-height: 20px;
  text-align: center;
  font-size: 16px;
  color: rgb(105, 105, 105);
  padding-top: 20px;
  padding-bottom: 20px;
  background-color: #fff;
  border: #c9bfbf solid 1px;
  display: flex;
  align-items: center;
  justify-content: center;
  text-decoration: none;
}

.examples-page .header .user a:hover {
  background-color: #e7e7e7;
}

.examples-page .header .user .log {
  flex: 1;
  border-radius: 10px 0 0 10px;
  border-right: none;
}

.examples-page .header .user .res {
  flex: 1;
  border-radius: 0px 10px 10px 0px;
}

.examples-page .bd {
  min-height: calc(100vh - 80px);
}

.examples-page .wrapper {
  display: flex;
}

.examples-page .content-area {
  flex: 1;
  padding: 20px;
}

.content-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 30px;
}

.content-header h1 {
  color: rgba(141, 143, 145, 1);
  font-size: 28px;
}

.category-filter {
  display: flex;
  gap: 15px;
}

.category-filter select {
  padding: 10px 15px;
  border: 2px solid #e2e2e2;
  border-radius: 5px;
  font-size: 16px;
  background-color: white;
  min-width: 150px;
}

.category-filter select:focus {
  outline: none;
  border-color: #1f67ee;
}

.examples-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 20px;
}

.example-card {
  background-color: white;
  border-radius: 10px;
  overflow: hidden;
  box-shadow: 0 4px 12px rgba(0,0,0,0.1);
  transition: transform 0.3s, box-shadow 0.3s;
}

.example-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 8px 16px rgba(0,0,0,0.15);
}

.example-preview {
  height: 150px;
  background: linear-gradient(135deg, #f0f7ff, #e2e2e2);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  position: relative;
}

.example-image {
  font-size: 20px;
  color: rgba(141, 143, 145, 1);
  font-weight: 600;
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.example-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.example-badge {
  position: absolute;
  top: 15px;
  right: 15px;
  padding: 5px 15px;
  border-radius: 15px;
  font-size: 12px;
  font-weight: 600;
  color: white;
}

.example-badge.easy {
  background-color: #2ecc71;
}

.example-badge.medium {
  background-color: #f39c12;
}

.example-badge.hard {
  background-color: #e74c3c;
}

.example-info {
  padding: 15px;
}

.example-info h3 {
  margin: 0 0 10px 0;
  color: #2c3e50;
  font-size: 18px;
}

.example-info p {
  margin: 0 0 10px 0;
  color: #666;
  font-size: 14px;
  line-height: 1.4;
  min-height: 42px;
}

.example-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-bottom: 10px;
}

.tag {
  background-color: #f0f7ff;
  color: #1f67ee;
  padding: 4px 10px;
  border-radius: 12px;
  font-size: 12px;
}

.example-stats {
  display: flex;
  justify-content: space-between;
  color: #888;
  font-size: 11px;
  margin-bottom: 8px;
}

.example-stats .stat {
  display: flex;
  align-items: center;
  gap: 3px;
}

.example-actions {
  padding: 8px 12px;
  background-color: #f8f9fa;
  border-top: 1px solid #e2e2e2;
  display: flex;
  gap: 4px;
}

.btn-preview, .btn-use, .btn-download {
  flex: 1;
  padding: 8px 0;
  border: none;
  border-radius: 3px;
  cursor: pointer;
  font-weight: 600;
  font-size: 12px;
}

.btn-preview {
  background-color: #bddbf1;
  color: rgba(141, 143, 145, 1);
}

.btn-preview:hover {
  background-color: rgb(142, 187, 233);
}

.btn-use {
  background-color: #bddbf1;
  color: rgba(141, 143, 145, 1);
}

.btn-use:hover {
  background-color: rgb(142, 187, 233);
}

.btn-download {
  background-color: #bddbf1;
  color: rgba(141, 143, 145, 1);
}

.btn-download:hover {
  background-color:rgb(142, 187, 233);
}

.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 20px;
  margin-top: 40px;
  padding: 20px;
  background-color: white;
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(0,0,0,0.05);
}

.page-btn {
  padding: 10px 20px;
  background-color: #1f67ee;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-weight: 600;
}

.page-btn:disabled {
  background-color: #a0aec0;
  cursor: not-allowed;
}

.page-info {
  font-size: 16px;
  color: #666;
}

/* 设置界面：复用卡片风格（与原“修改密码/API Key”页面一致） */
/* 右侧边栏 */
.examples-page .right {
  width: 200px;
  background-color: #bddbf1;
  box-shadow: 0 2px 8px rgba(0,0,0,0.15);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.examples-page .right .top {
  height: 120px;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding-top: 15px;
  background-color: #bddbf1;
}

.examples-page .right .logo {
  height: 40px;
  width: 200px;
  font-size: 0;
  color: rgba(141, 143, 145, 1);
  background: url(./logo2.png) no-repeat center center;
  background-size: 50%;
  margin-top: 10px;
  margin-bottom: 5px;
}

.examples-page .right h3 {
  color: rgba(141, 143, 145, 1);
  text-align: center;
  font-weight: 500;
  font-size: 18px;
}

.examples-page .right .content {
  color: rgba(141, 143, 145, 1);
  text-align: center;
  font-size: 12px;
}

.examples-page .right .bottom {
  flex: 1;
  padding: 10px 0;
}

.examples-page .right .bottom ul {
  display: flex;
  flex-direction: column;
}

.examples-page .right .bottom li {
  height: 60px;
  position: relative;
  transform-style: preserve-3d;
  transition: all 0.5s;
}

.examples-page .right .bottom li .back,
.examples-page .right .bottom li .front {
  display: block;
  width: 200px;
  height: 60px;
  line-height: 60px;
  align-items: center;
  padding-left: 20px;
  position: absolute;
  display: flex;
  text-decoration: none;
  color: inherit;
}

.examples-page .right .bottom li .front {
  background-color: #d8d8d8;
  transform: rotateY(-90deg) translateZ(100px);
}

.examples-page .right .bottom li .back {
  background-color: #bddbf1;
  transform:  translateZ(100px);
}

.examples-page .right .bottom li  i {
  flex: 1;
}

.examples-page .right .bottom li  .ico {
  transform: rotate(180deg);
  font-size: 13px;
}

.examples-page .right .bottom li span {
  font-size: 18px;
  color: rgba(141, 143, 145, 1);
  display: inline-block;
  margin-right: 15px;
}

.examples-page .right .bottom li i {
  font-style: normal;
  color: rgba(141, 143, 145, 1);
  font-size: 16px;
}

.examples-page .right .bottom li.active,
.examples-page .right .bottom li:hover {
  transform: rotateY(90deg);
}

/* 从 HomePage 跳转过来时，第一个 li 的翻转动画 */
.examples-page .right .bottom li.flip-from-home {
  animation: flipFromHome 0.5s ease-out;
}

/* 从 SketchesPage 跳转过来时，第二个 li 的翻转动画 */
.examples-page .right .bottom li.flip-from-sketches {
  animation: flipFromSketches 0.5s ease-out;
}

/* 从 ExamplesPage 跳转过来时，第三个 li 的翻转动画 */
.examples-page .right .bottom li.flip-from-examples {
  animation: flipFromExamples 0.5s ease-out;
}

@keyframes flipFromHome {
  0% {
    transform: rotateY(90deg);
  }
  100% {
    transform: rotateY(0);
  }
}

@keyframes flipFromSketches {
  0% {
    transform: rotateY(90deg);
  }
  100% {
    transform: rotateY(0);
  }
}

@keyframes flipFromExamples {
  0% {
    transform: rotateY(90deg);
  }
  100% {
    transform: rotateY(0);
  }
}

/* 响应式设计 */
@media (max-width: 1200px) {
  .examples-page .wrapper {
    flex-direction: column;
  }
  
  .examples-page .right {
    width: 100%;
    margin-top: 20px;
  }
  
  .categories ul {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
  }
  
  .categories li {
    flex: 1;
    min-width: 150px;
  }
}

@media (max-width: 768px) {
  .examples-page .header .wrapper {
    flex-direction: column;
    height: auto;
    padding: 10px;
  }
  
  .examples-page .header .logo {
    height: 60px;
    line-height: 60px;
    padding-left: 20px;
    min-width: auto;
    width: 100%;
    justify-content: center;
    margin-bottom: 10px;
  }
  
  .examples-page .header .user {
    margin-top: 0;
    margin-right: 0;
  }
  
  .content-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }
  
  .category-filter {
    width: 100%;
    flex-direction: column;
  }
  
  .category-filter select {
    width: 100%;
  }
  
  .examples-grid {
    grid-template-columns: 1fr;
  }
  
  .pagination {
    flex-direction: column;
    gap: 10px;
  }
}

</style>